"""Fit a reproducible English formula router and export portable JSON weights."""
import csv
import json
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
from generate import PROMPT, ROOT

def read(split):
    with (ROOT/'data'/f'{split}.csv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    return [r['instruction'].removeprefix(PROMPT) for r in rows], [r['response'] for r in rows]

def evaluate(model, questions, truth):
    labels = list(model.classes_)
    pred = model.predict(questions)
    return {'accuracy':accuracy_score(truth,pred), 'macro_f1':f1_score(truth,pred,average='macro'),
            'labels':labels, 'confusion':confusion_matrix(truth,pred,labels=labels).tolist()}

def train():
    questions, truth = read('train')
    validation = read('validation')
    baseline = make_pipeline(TfidfVectorizer(), MultinomialNB()).fit(questions,truth)
    trials = []
    for n in [1,2]:
        for strength in [1,10,50]:
            model = make_pipeline(TfidfVectorizer(ngram_range=(1,n),token_pattern=r'(?u)\b[a-z0-9]+\b'),
                                  LogisticRegression(C=strength,max_iter=500)).fit(questions,truth)
            score = evaluate(model,*validation)['macro_f1']
            trials.append((score,n,strength,model))
    score,n,strength,best = max(trials,key=lambda row:row[0])
    test = read('test')
    report = {'validation_macro_f1':score, 'ngram_max':n, 'C':strength,
              'baseline':evaluate(baseline,*test),'router':evaluate(best,*test)}
    print(json.dumps(report,indent=2))
    (ROOT/'results.json').write_text(json.dumps(report,indent=2))
    vec,clf = best.steps[0][1], best.steps[1][1]
    payload = {'labels':list(clf.classes_),'terms':vec.get_feature_names_out().tolist(),
               'idf':vec.idf_.tolist(),'weights':clf.coef_.tolist(),'bias':clf.intercept_.tolist(),
               'ngram_max':n}
    (ROOT/'weights.json').write_text(json.dumps(payload,separators=(',',':')))
    from audit import Router
    router = Router()
    assert all(router.predict(q)[0]==p for q,p in zip(test[0],best.predict(test[0])))
    with (ROOT/'predictions.csv').open('w',newline='',encoding='utf-8') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['question','truth','naive_bayes','metricguard'])
        writer.writerows(zip(*test,baseline.predict(test[0]),best.predict(test[0])))

if __name__=='__main__':
    train()
