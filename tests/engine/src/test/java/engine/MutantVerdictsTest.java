package engine;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;
import org.camunda.bpm.engine.ProcessEngine;
import org.camunda.bpm.engine.externaltask.ExternalTask;
import org.camunda.bpm.engine.externaltask.LockedExternalTask;
import org.camunda.bpm.engine.repository.DeploymentWithDefinitions;
import org.camunda.bpm.engine.repository.ProcessDefinition;
import org.camunda.bpm.engine.runtime.Job;
import org.camunda.bpm.engine.runtime.ProcessInstance;
import org.camunda.bpm.engine.task.Task;
import org.junit.jupiter.api.Test;

/**
 * Т1.2: recompute the engine verdict of the base diagram and every mutant and compare with
 * tests/mutants/engine_verdicts.tsv, which the Python tests rely on. Same procedure as the C7Matrix stand.
 * To refresh the file after a deliberate change: UPDATE_VERDICTS=1 mvn -f tests/engine/pom.xml test
 */
class MutantVerdictsTest {
  static final Path DIR = Path.of("tests/mutants");
  static final Path TSV = DIR.resolve("engine_verdicts.tsv");

  static String shorten(Throwable t) {
    String m = String.valueOf(t.getMessage()).replace('\n', ' ').replace('\t', ' ').replaceAll("\\s+", " ");
    m = m.replace("ENGINE-09005 Could not parse BPMN process. Errors: * ", "");
    return m.length() > 260 ? m.substring(0, 260) + "…" : m;
  }

  static List<String> compute() throws IOException {
    List<Path> files = new ArrayList<>();
    files.add(DIR.resolve("base_good1_collab.bpmn"));
    try (Stream<Path> s = Files.list(DIR)) {
      files.addAll(s.filter(p -> p.getFileName().toString().matches("[em]_.*\\.bpmn")).sorted().toList());
    }
    ProcessEngine pe = Engines.defaults();
    List<String> rows = new ArrayList<>();
    try {
      pe.getRepositoryService().createDeployment().addString("helper.bpmn", Engines.stubProcess("Process_Disburse")).deploy();
      Map<String, Object> vars = new HashMap<>();
      vars.put("approved", Boolean.TRUE);
      vars.put("onTime", Boolean.TRUE);
      vars.put("clients", Arrays.asList("a", "b"));
      for (Path f : files) {
        String name = f.getFileName().toString();
        List<ProcessDefinition> defs;
        try {
          DeploymentWithDefinitions d = pe.getRepositoryService().createDeployment().addInputStream(name, Files.newInputStream(f)).deployWithResult();
          defs = d.getDeployedProcessDefinitions();
        } catch (Exception e) {
          rows.add(name + "\tDEPLOY_FAIL\t-\t" + shorten(e));
          continue;
        }
        if (defs == null || defs.isEmpty()) {
          rows.add(name + "\tDEPLOY_OK\t-\tno executable process definition was deployed");
          continue;
        }
        String run = "RUN_OK";
        String msg;
        try {
          ProcessInstance pi = pe.getRuntimeService().startProcessInstanceById(defs.get(0).getId(), vars);
          for (int step = 0; step < 12; step++) {
            boolean progressed = false;
            for (Task t : pe.getTaskService().createTaskQuery().processInstanceId(pi.getId()).list()) {
              pe.getTaskService().complete(t.getId(), vars);
              progressed = true;
            }
            for (ExternalTask et : pe.getExternalTaskService().createExternalTaskQuery().processInstanceId(pi.getId()).list()) {
              for (LockedExternalTask l : pe.getExternalTaskService().fetchAndLock(10, "w").topic(et.getTopicName(), 10000L).execute()) {
                pe.getExternalTaskService().complete(l.getId(), "w");
                progressed = true;
              }
            }
            for (Job j : pe.getManagementService().createJobQuery().processInstanceId(pi.getId()).list()) {
              pe.getManagementService().executeJob(j.getId());
              progressed = true;
            }
            if (!progressed) {
              break;
            }
          }
          long active = pe.getRuntimeService().createProcessInstanceQuery().processInstanceId(pi.getId()).count();
          msg = active == 0 ? "instance completed" : "instance still waiting at " + pe.getRuntimeService().getActiveActivityIds(pi.getId());
        } catch (Exception e) {
          run = "RUN_FAIL";
          msg = shorten(e);
        }
        rows.add(name + "\tDEPLOY_OK\t" + run + "\t" + msg);
      }
    } finally {
      pe.close();
    }
    return rows;
  }

  @Test
  void storedVerdictsMatchTheEngine() throws IOException {
    List<String> lines = Files.readAllLines(TSV, StandardCharsets.UTF_8);
    List<String> header = new ArrayList<>();
    List<String> stored = new ArrayList<>();
    for (String line : lines) {
      if (line.startsWith("#") || line.startsWith("file\t")) {
        header.add(line);
      } else if (!line.isBlank()) {
        stored.add(line);
      }
    }
    List<String> actual = compute();
    if ("1".equals(System.getenv("UPDATE_VERDICTS"))) {
      List<String> out = new ArrayList<>(header);
      out.addAll(actual);
      Files.write(TSV, out, StandardCharsets.UTF_8);
      return;
    }
    assertEquals(String.join("\n", stored), String.join("\n", actual),
        "engine verdicts differ from tests/mutants/engine_verdicts.tsv");
  }
}
