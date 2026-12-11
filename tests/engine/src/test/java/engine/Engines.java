package engine;

import java.util.ArrayList;
import java.util.Arrays;
import org.camunda.bpm.engine.ProcessEngine;
import org.camunda.bpm.engine.ProcessEngineConfiguration;
import org.camunda.bpm.engine.impl.cfg.ProcessEngineConfigurationImpl;

/** Embedded engines. Only enforceHistoryTimeToLive may be switched off, and only where a test says why. */
final class Engines {
  private static int counter;

  private Engines() {}

  static ProcessEngine defaults() {
    return build(true);
  }

  /** Old user diagrams (before 7.20) have no history TTL: used only for the update-scenario originals (Т1.3). */
  static ProcessEngine withoutTtlEnforcement() {
    return build(false);
  }

  private static synchronized ProcessEngine build(boolean enforceTtl) {
    ProcessEngineConfigurationImpl cfg = (ProcessEngineConfigurationImpl)
        ProcessEngineConfiguration.createStandaloneInMemProcessEngineConfiguration();
    String name = "engine" + (++counter);
    cfg.setProcessEngineName(name);
    cfg.setJdbcUrl("jdbc:h2:mem:" + name + ";DB_CLOSE_DELAY=-1");
    cfg.setDatabaseSchemaUpdate("true");
    cfg.setJobExecutorActivate(false);
    if (!enforceTtl) {
      cfg.setEnforceHistoryTimeToLive(false);
    }
    return cfg.buildProcessEngine();
  }

  static String stubProcess(String key) {
    return "<?xml version=\"1.0\" encoding=\"UTF-8\"?><bpmn:definitions xmlns:bpmn=\"http://www.omg.org/spec/BPMN/20100524/MODEL\""
        + " xmlns:camunda=\"http://camunda.org/schema/1.0/bpmn\" id=\"D_" + key + "\" targetNamespace=\"http://bpmn.io/schema/bpmn\">"
        + "<bpmn:process id=\"" + key + "\" isExecutable=\"true\" camunda:historyTimeToLive=\"P1D\"><bpmn:startEvent id=\"s\"/>"
        + "<bpmn:endEvent id=\"e\"/><bpmn:sequenceFlow id=\"f\" sourceRef=\"s\" targetRef=\"e\"/></bpmn:process></bpmn:definitions>";
  }

  /** Scenario values: true/false, whole numbers, list:a|b|c, anything else is a string. */
  static Object value(String raw) {
    if (raw.equals("true") || raw.equals("false")) {
      return Boolean.valueOf(raw);
    }
    if (raw.matches("-?\\d+")) {
      return Long.valueOf(raw);
    }
    if (raw.startsWith("list:")) {
      return new ArrayList<>(Arrays.asList(raw.substring(5).split("\\|")));
    }
    return raw;
  }
}
