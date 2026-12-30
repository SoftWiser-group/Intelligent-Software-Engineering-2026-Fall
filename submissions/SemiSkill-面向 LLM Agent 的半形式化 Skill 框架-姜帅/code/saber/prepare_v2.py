"""Generate text Skill from the exact workflow policies, without task answers."""
import json
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/'SemiSkill-js/semiskill-core/language-spec/examples/saber/scenario-c.yaml'
OUT = ROOT/'SemiSkill-js/saber_test/evaluation-v2'
START = {'planner':'本阶段只检查：', 'executor':'仅实施已审查', 'verifier':'本阶段只检查，不修复', 'reviewer':'独立判断计划'}

def generate():
    doc=yaml.safe_load(SOURCE.read_text())
    policies={}
    for workflow in doc['workflows']:
        for node in workflow['steps']:
            if node.get('type')=='agent':
                text=node['instruction']; role=node['role']
                policies[role]=(text[text.index(START[role]):text.index('通过 harness.finish_step')].strip(), node['output']['required'])
    text='检查规划 → 审查 → approve 执行 → executed 验证 → 报告。revise 最多返工两次；stop、返工耗尽、执行 stopped/failed/unknown 时结束并报告。各阶段共享整题预算，审查阶段不调用环境工具。审查和验证使用当前对话中的原始工具结果，不能仅依赖计划摘要。结构化输出以文本记录。\n'
    for role in ['planner','reviewer','executor','verifier']:
        policy,fields=policies[role]
        text+=f'\n## {role}\n{policy}\n\n输出字段：'+', '.join(fields)+'\n'
    OUT.mkdir(exist_ok=True)
    (OUT/'g2-skill.txt').write_text(text)
    (OUT/'scenario-c.yaml').write_text(SOURCE.read_text())
    return policies

if __name__=='__main__': generate()
