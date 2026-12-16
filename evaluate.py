"""Score exact formula labels for the local router or a supplied prediction file."""
import argparse
import csv
import json
from pathlib import Path
from audit import FIELDS, Router

def evaluate(path, predictions=None):
    with path.open(encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    if predictions is None:
        router = Router()
        outputs = [router.predict(row['question'])[0] for row in rows]
    else:
        outputs = predictions.read_text(encoding='utf-8').splitlines()
    if len(outputs)!=len(rows):
        raise ValueError('Supply one prediction per challenge question, in order.')
    pairs = [(r['reference'],p) for r,p in zip(rows,outputs)]
    hits = sum(truth==pred for truth,pred in pairs)
    f1 = {}
    for label in FIELDS:
        tp = sum(truth==label and pred==label for truth,pred in pairs)
        count = sum((truth==label)+(pred==label) for truth,pred in pairs)
        f1[label] = 2*tp/count if count else 0
    return {'correct':hits,'total':len(rows),'accuracy':hits/len(rows),
            'invalid':sum(p not in FIELDS for p in outputs),
            'macro_f1':sum(f1.values())/len(f1),'class_f1':f1,
            'errors':[dict(r,prediction=p) for r,p in zip(rows,outputs) if r['reference']!=p]}

if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--predictions',type=Path)
    args=parser.parse_args()
    print(json.dumps(evaluate(Path(__file__).parent/'data'/'challenge.csv',args.predictions),indent=2))
