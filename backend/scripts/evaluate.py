import json,os
from pathlib import Path
from statistics import mean
from backend.app.parser import parse
from backend.app.preprocess import condense
from backend.app.tokens import measure,serialize
from backend.app.llm import analyze,LLMError
ROOT=Path(__file__).resolve().parents[1]/'data'
def main():
    ground=json.loads((ROOT/'ground_truth.json').read_text()); rows=[]; scores=[]; reductions=[]; byte_reductions=[]
    for name,truth in ground.items():
        logs=(ROOT/'incidents'/f'{name}.log').read_text(); summary=condense(parse(logs),window='all'); pred='Not evaluated'; top=three='N/A'; byte_reductions.append(100*(1-len(serialize(summary).encode())/len(logs.encode())))
        try:
            stats=measure(logs,summary); reductions.append(stats['reduction_pct'])
        except (ImportError,OSError):
            stats=dict(raw_tokens='N/A',condensed_tokens='N/A',reduction_pct='N/A')
        if os.getenv('ANTHROPIC_API_KEY') and os.getenv('MODEL_NAME'):
            try:
                causes=sorted(analyze(summary).root_causes,key=lambda c:c.rank); pred=causes[0].hypothesis; match=lambda s:any(k.lower() in s.lower() for k in truth['keywords']); top=match(pred); three=any(match(c.hypothesis) for c in causes[:3]); scores.append(top)
            except LLMError as e: pred=str(e)
        rows.append(f"| {name} | {truth['root_cause']} | {pred.replace('|','/')} | {top} | {three} | {stats['raw_tokens']} | {stats['condensed_tokens']} | {stats['reduction_pct']} |")
    x=f'{mean(reductions):.2f}%' if len(reductions)==len(ground) else 'Not measured'; y=sum(scores) if len(scores)==len(ground) else 'Not measured'; result=f'# Evaluation\n\n| Incident | Planted cause | Prediction | Top 1 | Top 3 | Raw | Condensed | Reduction |\n|---|---|---|---|---|---:|---:|---:|\n'+ '\n'.join(rows)+f'\n\nX = {x}; Y = {y}; Z = {len(ground)}. Live completed: {len(scores)}.\n\nMean UTF-8 byte reduction (not token reduction): {mean(byte_reductions):.2f}%.\n'; Path('results.md').write_text(result); print(result)
if __name__=='__main__': main()
