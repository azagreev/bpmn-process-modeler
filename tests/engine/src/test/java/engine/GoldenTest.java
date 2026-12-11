package engine;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Stream;
import org.camunda.bpm.engine.ProcessEngine;
import org.camunda.bpm.engine.repository.DeploymentBuilder;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestFactory;

/** Т1.1: every golden diagram deploys on a default engine and every scenario reaches its expected outcome. */
class GoldenTest {
  static final Path GOLDEN = Path.of("tests/golden");

  static List<Path> goldenDirs() throws IOException {
    try (Stream<Path> s = Files.list(GOLDEN)) {
      return s.filter(Files::isDirectory).sorted().toList();
    }
  }

  @Test
  void atLeastSixGoldenDiagrams() throws IOException {
    assertTrue(goldenDirs().size() >= 6, "need at least six golden diagrams, found " + goldenDirs().size());
  }

  @TestFactory
  List<DynamicTest> scenarios() throws IOException {
    List<DynamicTest> tests = new ArrayList<>();
    for (Path dir : goldenDirs()) {
      List<Path> scenarioFiles;
      try (Stream<Path> s = Files.list(dir.resolve("scenarios"))) {
        scenarioFiles = s.filter(p -> p.toString().endsWith(".scn")).sorted().toList();
      }
      tests.add(DynamicTest.dynamicTest(dir.getFileName() + " has scenarios", () -> assertFalse(scenarioFiles.isEmpty())));
      for (Path file : scenarioFiles) {
        tests.add(DynamicTest.dynamicTest(dir.getFileName() + "/" + file.getFileName(), () -> runOne(dir, new Scenario(file))));
      }
    }
    return tests;
  }

  private static void runOne(Path dir, Scenario scenario) throws IOException {
    ProcessEngine pe = Engines.defaults();
    try {
      DeploymentBuilder db = pe.getRepositoryService().createDeployment().name(dir.getFileName().toString());
      try (Stream<Path> s = Files.list(dir)) {
        for (Path bpmn : s.filter(p -> p.toString().endsWith(".bpmn")).sorted().toList()) {
          db.addInputStream(bpmn.getFileName().toString(), Files.newInputStream(bpmn));
        }
      }
      for (String key : scenario.stubs) {
        db.addString("stub_" + key + ".bpmn", Engines.stubProcess(key));
      }
      db.deploy();
      scenario.run(pe);
    } finally {
      pe.close();
    }
  }
}
