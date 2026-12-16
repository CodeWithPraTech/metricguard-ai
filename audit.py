"""Portable text classifier plus a deterministic KPI calculator. Python 3.10+."""
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
import json
import math
from pathlib import Path
import re

PAIR = ('old_success','old_total','new_success','new_total')
FIELDS = {'relative_change':('old','new'), 'share':('part','total'),
          'pooled_rate':('a_success','a_total','b_success','b_total'),
          'rate_growth':PAIR,'point_change':PAIR,
          'margin':('revenue','cost'),'markup':('revenue','cost')}
FORMULAS = {
    'relative_change':'100 × (new − old) / old',
    'share':'100 × part / total',
    'pooled_rate':'100 × (a_success + b_success) / (a_total + b_total)',
    'rate_growth':'100 × (new rate / old rate − 1)',
    'point_change':'100 × (new rate − old rate)',
    'margin':'100 × (revenue − cost) / revenue',
    'markup':'100 × (revenue − cost) / cost'
}

class Router:
    def __init__(self):
        self.model = json.loads(Path(__file__).with_name('weights.json').read_text())
        self.index = {t:i for i,t in enumerate(self.model['terms'])}

    def predict(self,question):
        words = re.findall('[a-z0-9]+',question.lower())
        terms = list(words)
        if self.model['ngram_max']==2:
            terms.extend(a+' '+b for a,b in zip(words,words[1:]))
        counts = Counter(self.index[t] for t in terms if t in self.index)
        vec = {i:n*self.model['idf'][i] for i,n in counts.items()}
        norm = math.sqrt(sum(x*x for x in vec.values()))
        if not norm:
            return None,0
        logits = [bias+sum(row[i]*x/norm for i,x in vec.items())
                  for bias,row in zip(self.model['bias'],self.model['weights'])]
        winner = logits.index(max(logits))
        score = 1/sum(math.exp(x-logits[winner]) for x in logits)
        return self.model['labels'][winner],score

def number(x):
    try:
        value = Decimal(str(x))
    except InvalidOperation:
        raise ValueError('Enter a number.') from None
    if not value.is_finite() or abs(value)>Decimal('1e18') or value.as_tuple().exponent < -10:
        raise ValueError('Use finite numbers up to 1e18 with at most ten decimals.')
    return value

def calculate(label,values,claim=None):
    fields = FIELDS[label]
    missing = [k for k in fields if values.get(k) in (None,'')]
    if missing:
        raise ValueError('Missing inputs: '+', '.join(missing))
    data = [number(values[k]) for k in fields]
    if min(data)<0:
        raise ValueError('Expected nonnegative source values.')
    a,b = data[:2]
    if label in ('share','pooled_rate','rate_growth','point_change'):
        for count,total in zip(data[::2],data[1::2]):
            if not total or count>total:
                raise ValueError('Require a positive total and a part no greater than it.')
    if label=='relative_change':
        numerator,denominator = b-a,a
    elif label=='share':
        numerator,denominator = a,b
    elif label in ('margin','markup'):
        numerator,denominator = a-b,a if label=='margin' else b
    else:
        c,d = data[2:]
        if label=='pooled_rate':
            numerator,denominator = a+c,b+d
        elif label=='point_change':
            numerator,denominator = c*b-a*d,b*d
        else:
            numerator,denominator = c*b-a*d,a*d
    if not denominator:
        raise ValueError('Zero denominator. Request another comparison basis.')
    result = (100*numerator/denominator).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    verdict = 'calculated'
    if claim is not None:
        verdict = 'match' if number(claim).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)==result else 'mismatch'
    return dict(label=label,formula=FORMULAS[label],value=str(result),unit='pp' if label=='point_change' else '%',verdict=verdict)

if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('question')
    parser.add_argument('--values',nargs='*',default=[],help='key=value pairs')
    parser.add_argument('--claim')
    args = parser.parse_args()
    label,score = Router().predict(args.question)
    output = {'suggested_formula':label,'model_score':round(score,4),'fields':FIELDS.get(label,[])}
    if score<0.5:
        output['review']='Please clarify the metric before calculating.'
    elif args.values:
        try:
            output.update(calculate(label,dict(x.split('=',1) for x in args.values),args.claim))
        except ValueError as error:
            output['review']=str(error)
    print(json.dumps(output,indent=2,ensure_ascii=True))
