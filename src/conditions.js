// Conditions written in the prayer files, such as "tachanun && mondayThursday".
// A name can be true, false or undefined. Undefined means that the calendar does
// not decide it, and text is hidden only when its condition is definitely false.
function evaluate(expression,context){
 const tokens=expression.match(/\w+|&&|\|\||[!()]/g);
 let at=0;
 function unary(){
  const token=tokens[at++];
  if(token==='!'){const value=unary();return value===undefined?value:!value}
  if(token==='('){const value=either();at++;return value}
  return context[token]
 }
 function both(){
  let value=unary();
  while(tokens[at]==='&&'){at++;const next=unary();value=value===false||next===false?false:value===undefined||next===undefined?undefined:true}
  return value
 }
 function either(){
  let value=both();
  while(tokens[at]==='||'){at++;const next=both();value=value===true||next===true?true:value===undefined||next===undefined?undefined:false}
  return value
 }
 return either()
}
// data-scope covers a whole prayer, up to the next element that has data-scope.
// data-when covers one element.
function conditionalNodes(main){
 const list=[];
 let scope='';
 for(const node of main.children){
  if(node.dataset.scope!==undefined)scope=node.dataset.scope;
  if(node.tagName==='FOOTER')break;
  if(scope)list.push([node,scope]);
 }
 for(const node of main.querySelectorAll('[data-when]'))list.push([node,node.dataset.when]);
 return list
}
function hiddenNodes(list,context){
 const hidden=new Set(),results=new Map();
 for(const [node,expression] of list){
  if(!results.has(expression))results.set(expression,evaluate(expression,context));
  if(results.get(expression)===false)hidden.add(node);
 }
 return hidden
}
