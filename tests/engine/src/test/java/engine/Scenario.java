package engine;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.camunda.bpm.engine.ProcessEngine;
import org.camunda.bpm.engine.externaltask.ExternalTask;
import org.camunda.bpm.engine.externaltask.LockedExternalTask;
import org.camunda.bpm.engine.history.HistoricActivityInstance;
import org.camunda.bpm.engine.management.JobDefinition;
import org.camunda.bpm.engine.runtime.Job;
import org.camunda.bpm.engine.runtime.ProcessInstance;
import org.camunda.bpm.engine.task.Task;

/**
 * A golden-diagram scenario: an ordered list of steps, one per line ("#" starts a comment).
 *
 * <pre>
 * main     &lt;processKey&gt;                 process to start (required, first)
 * stub     &lt;processKey&gt;                 deploy an empty stand-in for a called process
 * start    [k=v ...]                      start the instance; initiator is never passed
 * complete &lt;activityId&gt; [k=v ...]      complete the user task or external task waiting there
 * correlate &lt;messageName&gt; [k=v ...]    correlate a message to the instance
 * timer    &lt;activityId&gt;                 fire the timer job of that boundary or catch event
 * end      &lt;endEventId&gt;                 expect: instance finished and this end event was reached
 * wait     &lt;activityId&gt;                 expect: instance is waiting at this activity
 * </pre>
 *
 * After every step all non-timer jobs (async continuations) are executed.
 */
final class Scenario {
  final Path file;
  final List<String[]> steps = new ArrayList<>();
  String main;
  final List<String> stubs = new ArrayList<>();

  Scenario(Path file) throws IOException {
    this.file = file;
    for (String raw : Files.readAllLines(file, StandardCharsets.UTF_8)) {
      String line = raw.strip();
      if (line.isEmpty() || line.startsWith("#")) {
        continue;
      }
      String[] parts = line.split("\\s+");
      switch (parts[0]) {
        case "main" -> main = parts[1];
        case "stub" -> stubs.add(parts[1]);
        case "start", "complete", "correlate", "timer", "end", "wait" -> steps.add(parts);
        default -> throw new IllegalArgumentException(file + ": unknown step '" + parts[0] + "'");
      }
    }
    if (main == null) {
      throw new IllegalArgumentException(file + ": no 'main' line");
    }
  }

  private static Map<String, Object> vars(String[] parts, int from) {
    Map<String, Object> vars = new LinkedHashMap<>();
    for (int i = from; i < parts.length; i++) {
      String[] kv = parts[i].split("=", 2);
      if (kv.length != 2) {
        throw new IllegalArgumentException("bad variable '" + parts[i] + "'");
      }
      vars.put(kv[0], Engines.value(kv[1]));
    }
    return vars;
  }

  /** Runs the scenario on an engine where the golden files are already deployed. Throws AssertionError on mismatch. */
  void run(ProcessEngine pe) {
    String pi = null;
    int n = 0;
    for (String[] s : steps) {
      n++;
      String where = file.getFileName() + " step " + n + " (" + String.join(" ", s) + ")";
      switch (s[0]) {
        case "start" -> {
          ProcessInstance instance = pe.getRuntimeService().startProcessInstanceByKey(main, vars(s, 1));
          pi = instance.getId();
        }
        case "complete" -> {
          need(pi, where);
          boolean done = false;
          for (Task t : pe.getTaskService().createTaskQuery().processInstanceId(pi).taskDefinitionKey(s[1]).list()) {
            pe.getTaskService().complete(t.getId(), vars(s, 2));
            done = true;
          }
          for (ExternalTask et : pe.getExternalTaskService().createExternalTaskQuery().processInstanceId(pi).activityId(s[1]).list()) {
            for (LockedExternalTask l : pe.getExternalTaskService().fetchAndLock(50, "scenario").topic(et.getTopicName(), 60000L).execute()) {
              if (l.getId().equals(et.getId())) {
                pe.getExternalTaskService().complete(l.getId(), "scenario", vars(s, 2));
                done = true;
              } else {
                pe.getExternalTaskService().unlock(l.getId());
              }
            }
          }
          if (!done) {
            throw new AssertionError(where + ": nothing to complete; " + state(pe, pi));
          }
        }
        case "correlate" -> {
          need(pi, where);
          pe.getRuntimeService().createMessageCorrelation(s[1]).processInstanceId(pi).setVariables(vars(s, 2)).correlate();
        }
        case "timer" -> {
          need(pi, where);
          boolean fired = false;
          for (Job j : pe.getManagementService().createJobQuery().processInstanceId(pi).timers().list()) {
            JobDefinition jd = pe.getManagementService().createJobDefinitionQuery().jobDefinitionId(j.getJobDefinitionId()).singleResult();
            if (jd != null && s[1].equals(jd.getActivityId())) {
              pe.getManagementService().executeJob(j.getId());
              fired = true;
              break;
            }
          }
          check(fired, where + ": no timer job for " + s[1]);
        }
        case "end" -> {
          need(pi, where);
          if (pe.getRuntimeService().createProcessInstanceQuery().processInstanceId(pi).count() != 0) {
            throw new AssertionError(where + ": instance still waiting at " + pe.getRuntimeService().getActiveActivityIds(pi));
          }
          List<HistoricActivityInstance> ends = pe.getHistoryService().createHistoricActivityInstanceQuery()
              .processInstanceId(pi).activityId(s[1]).finished().list();
          check(!ends.isEmpty(), where + ": end event " + s[1] + " was not reached; path " + path(pe, pi));
        }
        case "wait" -> {
          need(pi, where);
          check(pe.getRuntimeService().createProcessInstanceQuery().processInstanceId(pi).count() == 1,
              where + ": instance is not active; path " + path(pe, pi));
          List<String> active = pe.getRuntimeService().getActiveActivityIds(pi);
          check(active.contains(s[1]), where + ": waiting at " + active);
        }
        default -> throw new IllegalStateException(s[0]);
      }
      if (pi != null) {
        runAsyncJobs(pe, pi);
      }
    }
  }

  private static void runAsyncJobs(ProcessEngine pe, String pi) {
    for (int round = 0; round < 20; round++) {
      List<Job> jobs = pe.getManagementService().createJobQuery().processInstanceId(pi).messages().list();
      if (jobs.isEmpty()) {
        return;
      }
      for (Job j : jobs) {
        pe.getManagementService().executeJob(j.getId());
      }
    }
  }

  static String path(ProcessEngine pe, String pi) {
    StringBuilder sb = new StringBuilder();
    for (HistoricActivityInstance h : pe.getHistoryService().createHistoricActivityInstanceQuery()
        .processInstanceId(pi).orderPartiallyByOccurrence().asc().list()) {
      sb.append(h.getActivityId()).append(h.getEndTime() == null ? "(open)" : "").append(" > ");
    }
    return sb.toString();
  }

  private static String state(ProcessEngine pe, String pi) {
    if (pe.getRuntimeService().createProcessInstanceQuery().processInstanceId(pi).count() == 0) {
      return "instance already finished; path " + path(pe, pi);
    }
    return "waiting at " + pe.getRuntimeService().getActiveActivityIds(pi);
  }

  private static void need(String pi, String where) {
    check(pi != null, where + ": 'start' must come first");
  }

  private static void check(boolean ok, String message) {
    if (!ok) {
      throw new AssertionError(message);
    }
  }
}
