// Run the same published linear classifier entirely in the visitor's browser.
const vocabulary=new Map(model.terms.map((word,i)=>[word,i]));
function classify(question) {
  const words=question.toLowerCase().match(/[a-z0-9]+/g)||[];
  const terms=words.slice();
  if(model.ngram_max===2){
    for(let i=1;i<words.length;i++)terms.push(words[i-1]+' '+words[i]);
  }
  const vector=new Map();
  for(const word of terms){
    const id=vocabulary.get(word);
    if(id!==undefined)vector.set(id,(vector.get(id)||0)+model.idf[id]);
  }
  const norm=Math.hypot(...vector.values());
  if(!norm)return {suggestion:null,score:0};
  const logits=model.weights.map((row,i)=>{
    let total=model.bias[i];
    for(const [id,weight] of vector)total+=row[id]*weight/norm;
    return total;
  });
  const max=Math.max(...logits);
  const score=1/logits.reduce((sum,value)=>sum+Math.exp(value-max),0);
  return {suggestion:model.labels[logits.indexOf(max)],score};
}

// Parse to a shared integer scale. Use exact rational arithmetic until display.
function decimal(value) {
  const match=String(value).trim().match(/^([+-]?)(\d*)(?:\.(\d*))?$/);
  if(!match||!(match[2]||match[3])||(match[3]||'').length>10)throw Error('Enter a plain number with up to ten decimals.');
  const amount=BigInt((match[2]||'0')+(match[3]||'').padEnd(10,'0'));
  if(amount>10n**28n)throw Error('Amounts cannot exceed 10 to the power of 18.');
  return match[1]==='-'?-amount:amount;
}
function rounded(n,d) {
  if(!d)throw Error('Zero denominator. Request another comparison basis.');
  const magnitude=n<0n?-n:n;
  return (n<0n?-1n:1n)*((2n*magnitude+d)/(2n*d));
}
function auditValues(key,values,claim) {
  const nums=fieldsByLabel[key].map(k=>decimal(values[k]));
  if(nums.some(n=>n<0n))throw Error('Expected nonnegative source values.');
  const [a,b,c,d]=nums;
  if(['share','rate_growth','pooled_rate','point_change'].includes(key)){
    for(let i=0;i<nums.length;i+=2){
      if(!nums[i+1]||nums[i]>nums[i+1])throw Error('The total must be positive and at least as large as the part.');
    }
  }
  let ratio;
  switch(key){
    case 'margin':ratio=[a-b,a];break;
    case 'markup':ratio=[a-b,b];break;
    case 'relative_change':ratio=[b-a,a];break;
    case 'share':ratio=[a,b];break;
    case 'point_change':ratio=[c*b-a*d,b*d];break;
    case 'pooled_rate':ratio=[a+c,b+d];break;
    case 'rate_growth':ratio=[c*b-a*d,a*d];break;
    default:throw Error('Choose a formula first.');
  }
  const cents=rounded(10000n*ratio[0],ratio[1]);
  const abs=cents<0n?-cents:cents;
  const value=(cents<0n?'-':'')+String(abs/100n)+'.'+String(abs%100n).padStart(2,'0');
  const verdict=rounded(decimal(claim),100000000n)===cents?'match':'mismatch';
  return {value,verdict,unit:key==='point_change'?'pp':'%'};
}
async function query(extra={}){
  try{
    const output={...classify(el('question').value),fields:fieldsByLabel,formulas};
    if(extra.values)output.audit=auditValues(extra.override,extra.values,extra.claim);
    return output;
  }catch(error){return {error:error.message}}
}
