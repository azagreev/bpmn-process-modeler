"""Single-fault mutants of the engine-verified base diagram base_good1_collab.bpmn.

Run from the repository root:  python3 tests/mutants/make_mutants.py
It rewrites tests/mutants/*.bpmn (except the base); an optional argument names another output folder. Text surgery, stdlib only.
m_* are structural/visual faults, e_* are faults taken from real Camunda 7.24 behaviour.
Engine verdicts: tests/mutants/engine_verdicts.tsv; expectations: tests/mutants/expected.tsv.
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
src_path = HERE / "base_good1_collab.bpmn"
out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
out.mkdir(parents=True, exist_ok=True)
g = src_path.read_text(encoding='utf-8')
def w(name, text):
    assert text != g, name
    (out / (name + '.bpmn')).write_text(text, encoding='utf-8')
def rep(old, new, text=None):
    text = g if text is None else text
    assert old in text, old
    return text.replace(old, new)
COND = '<bpmn:conditionExpression xsi:type="bpmn:tFormalExpression" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">${approved}</bpmn:conditionExpression>'
# ---- m_*: structural / DI / language faults
w('m_no_di', re.sub(r'\s*<bpmndi:BPMNDiagram.*?</bpmndi:BPMNDiagram>', '', g, flags=re.S))
w('m_dangling_flow', rep('sourceRef="Activity_Notify" targetRef="Activity_Sub"', 'sourceRef="Activity_Notify" targetRef="Activity_Missing"'))
t = re.sub(r'\s*<bpmn:startEvent.*?</bpmn:startEvent>', '', g, flags=re.S)
t = re.sub(r'\s*<bpmn:sequenceFlow id="Flow_1"[^>]*/>', '', t)
t = t.replace('<bpmn:flowNodeRef>StartEvent_1</bpmn:flowNodeRef>', '').replace('<bpmn:incoming>Flow_1</bpmn:incoming>', '')
t = re.sub(r'\s*<bpmndi:BPMNShape id="StartEvent_1_di".*?</bpmndi:BPMNShape>', '', t, flags=re.S)
t = re.sub(r'\s*<bpmndi:BPMNEdge id="Flow_1_di".*?</bpmndi:BPMNEdge>', '', t, flags=re.S)
w('m_no_start_event', t)
w('m_msgflow_inside_pool', rep('sourceRef="Activity_Notify" targetRef="Participant_Client"', 'sourceRef="Activity_Notify" targetRef="Activity_Sub"'))
w('m_lane_ref_missing_node', rep('<bpmn:flowNodeRef>Activity_Sub</bpmn:flowNodeRef>', '<bpmn:flowNodeRef>Activity_Ghost</bpmn:flowNodeRef>'))
w('m_duplicate_id', rep('id="EndEvent_Rejected" name', 'id="EndEvent_Done" name'))
w('m_english_name', rep('name="Заявка подана"', 'name="Start"'))
w('m_missing_edge', re.sub(r'\s*<bpmndi:BPMNEdge id="Flow_3_di".*?</bpmndi:BPMNEdge>', '', g, flags=re.S))
w('m_missing_shape', re.sub(r'\s*<bpmndi:BPMNShape id="Activity_Notify_di".*?</bpmndi:BPMNShape>', '', g, flags=re.S))
w('m_auto_loop', rep('<bpmn:sequenceFlow id="Flow_4" sourceRef="Activity_Sub" targetRef="EndEvent_Done"/>',
   '<bpmn:sequenceFlow id="Flow_4" sourceRef="Activity_Sub" targetRef="EndEvent_Done"/>\n    <bpmn:sequenceFlow id="Flow_Loop" sourceRef="Activity_Sub" targetRef="Activity_Notify"/>'))
# ---- e_*: faults by real engine behaviour
w('e_no_historyTimeToLive', rep(' camunda:historyTimeToLive="P180D"', ''))
w('e_xor_flows_without_conditions', rep(COND, '', rep(' default="Flow_No"', '')))
w('e_default_flow_has_condition', rep('sourceRef="Gateway_Ok" targetRef="EndEvent_Rejected"/>', 'sourceRef="Gateway_Ok" targetRef="EndEvent_Rejected">' + COND.replace('${approved}', '${!approved}') + '</bpmn:sequenceFlow>'))
w('e_feel_style_condition', rep('${approved}</bpmn:conditionExpression>', '= approved</bpmn:conditionExpression>'))
w('e_camunda_calledElement', rep(' calledElement="Process_Disburse"', ' camunda:calledElement="Process_Disburse"'))
ann = re.search(r'\s*<bpmn:textAnnotation.*?</bpmn:textAnnotation>\s*<bpmn:association[^>]*/>', g, flags=re.S).group(0)
t = g.replace(ann, '')
t = rep('</bpmn:laneSet>', '</bpmn:laneSet>' + ann, t)
w('e_annotation_before_flow_nodes', t)
w('e_external_task_no_topic', rep(' camunda:topic="notify"', ''))
w('e_service_task_no_implementation', rep(' camunda:type="external" camunda:topic="notify"', ''))
w('e_di_shape_refs_missing_element', rep('<bpmndi:BPMNShape id="Activity_Notify_di" bpmnElement="Activity_Notify"', '<bpmndi:BPMNShape id="Activity_Notify_di" bpmnElement="Activity_Ghost"'))
w('e_no_targetNamespace', re.sub(r' targetNamespace="[^"]*"', '', g, count=1))
w('e_comment_before_xml_declaration', '<!-- Knowledge source: snapshot 2026-04-26 -->\n' + g)
w('e_multiInstance_inputCollection', rep('camunda:topic="notify"><bpmn:incoming>Flow_Yes</bpmn:incoming><bpmn:outgoing>Flow_3</bpmn:outgoing>', 'camunda:topic="notify"><bpmn:incoming>Flow_Yes</bpmn:incoming><bpmn:outgoing>Flow_3</bpmn:outgoing><bpmn:multiInstanceLoopCharacteristics inputCollection="${clients}"/>'))
w('e_async_hyphen_attribute', rep(' camunda:topic="notify"', ' camunda:topic="notify" camunda:async-before="true"'))
w('e_cyrillic_candidate_group', rep('camunda:candidateGroups="managers"', 'camunda:candidateGroups="Менеджер"'))
# ---- e_*: rules added in v2.3.2 (PR 7)
w('e_initiator_without_declaration', rep('camunda:candidateGroups="managers"', 'camunda:assignee="${initiator}"'))
w('e_empty_subprocess', rep('<bpmn:callActivity id="Activity_Sub" name="Выдать кредит" calledElement="Process_Disburse"><bpmn:incoming>Flow_3</bpmn:incoming><bpmn:outgoing>Flow_4</bpmn:outgoing></bpmn:callActivity>',
   '<bpmn:subProcess id="Activity_Sub" name="Выдать кредит"><bpmn:incoming>Flow_3</bpmn:incoming><bpmn:outgoing>Flow_4</bpmn:outgoing></bpmn:subProcess>'))
w('e_child_order_inside_node', rep('<bpmn:incoming>Flow_1</bpmn:incoming><bpmn:outgoing>Flow_2</bpmn:outgoing></bpmn:userTask>', '<bpmn:outgoing>Flow_2</bpmn:outgoing><bpmn:incoming>Flow_1</bpmn:incoming></bpmn:userTask>'))
t = rep(' default="Flow_No"', '')
t = rep('<bpmn:outgoing>Flow_Yes</bpmn:outgoing><bpmn:outgoing>Flow_No</bpmn:outgoing>', '<bpmn:outgoing>Flow_Yes</bpmn:outgoing>', t)
t = rep('${approved}</bpmn:conditionExpression>', '${approved == false}</bpmn:conditionExpression>', t)
t = rep('<bpmn:sequenceFlow id="Flow_No" name="Нет" sourceRef="Gateway_Ok" targetRef="EndEvent_Rejected"/>', '', t)
t = rep('<bpmn:endEvent id="EndEvent_Rejected" name="Заявка отклонена"><bpmn:incoming>Flow_No</bpmn:incoming></bpmn:endEvent>', '', t)
t = rep('<bpmn:flowNodeRef>EndEvent_Rejected</bpmn:flowNodeRef>', '', t)
t = re.sub(r'\s*<bpmndi:BPMNShape id="EndEvent_Rejected_di".*?</bpmndi:BPMNShape>', '', t, flags=re.S)
t = re.sub(r'\s*<bpmndi:BPMNEdge id="Flow_No_di".*?</bpmndi:BPMNEdge>', '', t, flags=re.S)
w('e_single_xor_branch_with_condition', t)
w('e_juel_reserved_word', rep('${approved}</bpmn:conditionExpression>', '${empty}</bpmn:conditionExpression>'))
w('e_historyTimeToLive_bad_format', rep('camunda:historyTimeToLive="P180D"', 'camunda:historyTimeToLive="180 days"'))
w('e_empty_variableMappingClass', rep(' calledElement="Process_Disburse"', ' calledElement="Process_Disburse" camunda:variableMappingClass=""'))
t = rep('<bpmn:callActivity id="Activity_Sub" name="Выдать кредит" calledElement="Process_Disburse"><bpmn:incoming>Flow_3</bpmn:incoming><bpmn:outgoing>Flow_4</bpmn:outgoing></bpmn:callActivity>',
   '<bpmn:subProcess id="Activity_Sub" name="Выдать кредит"><bpmn:incoming>Flow_3</bpmn:incoming><bpmn:outgoing>Flow_4</bpmn:outgoing>'
   '<bpmn:startEvent id="Sub_Start"><bpmn:outgoing>Sub_F1</bpmn:outgoing></bpmn:startEvent>'
   '<bpmn:endEvent id="Sub_End"><bpmn:incoming>Sub_F1</bpmn:incoming></bpmn:endEvent>'
   '<bpmn:sequenceFlow id="Sub_F1" sourceRef="Sub_Start" targetRef="Sub_End"/></bpmn:subProcess>')
t = rep('bpmnElement="Activity_Sub"', 'bpmnElement="Activity_Sub" isExpanded="false"', t)
w('e_collapsed_subprocess_without_plane', t)
