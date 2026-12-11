package engine;

import static org.junit.jupiter.api.Assertions.assertFalse;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.stream.Stream;
import org.camunda.bpm.engine.ProcessEngine;
import org.junit.jupiter.api.Test;

/** Т1.3: the update-scenario originals deploy as old user diagrams do, i.e. with history TTL enforcement off. */
class UpdateFixturesTest {
  @Test
  void originalsDeployWithoutTtlEnforcement() throws IOException {
    List<Path> originals;
    try (Stream<Path> s = Files.walk(Path.of("tests/fixtures/mixed_input"))) {
      originals = s.filter(p -> p.getFileName().toString().equals("original.bpmn")).sorted().toList();
    }
    assertFalse(originals.isEmpty());
    for (Path f : originals) {
      ProcessEngine pe = Engines.withoutTtlEnforcement();
      try {
        pe.getRepositoryService().createDeployment().addInputStream(f.getParent().getFileName() + ".bpmn", Files.newInputStream(f)).deploy();
      } finally {
        pe.close();
      }
    }
  }
}
