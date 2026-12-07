(function(root){
'use strict';
const data=typeof module==='object'&&module.exports?require('./exchange-data.js'):root.MIDWAY_EXCHANGE;
const nodes=data.tracks.flatMap(t=>t.nodes),byId=new Map(nodes.map(n=>[n.id,n]));
const MAX_BUDGET=cost(nodes.map(n=>n.id));
function cost(ids){return ids.reduce((n,id)=>n+(byId.get(id)?.cost||0),0);}
function pathTo(id){const node=byId.get(id);if(!node)return [];return [...new Set([...node.requires.flatMap(pathTo),id])];}
function normalize(raw){
 const value=raw&&typeof raw==='object'?raw:{};
 const budget=Number.isInteger(value.budget)?Math.min(MAX_BUDGET,Math.max(0,value.budget)):0;
 const input=new Set(Array.isArray(value.selected)?value.selected.filter(id=>typeof id==='string'&&byId.has(id)):[]);
 const selected=nodes.filter(n=>input.has(n.id)&&pathTo(n.id).every(id=>input.has(id))).map(n=>n.id);
 return {schema:1,budget,selected:cost(selected)<=budget?selected:[]};
}
function summary(state){const s=normalize(state),spent=cost(s.selected);return {spent,remaining:s.budget-spent,count:s.selected.length};}
function quote(state,id){const s=normalize(state);const add=pathTo(id).filter(n=>!s.selected.includes(n));return {ids:add,cost:cost(add),affordable:cost(add)<=summary(s).remaining};}
function toggle(state,id){
 const s=normalize(state);if(!byId.has(id))return {state:s,error:'Неизвестное улучшение.'};
 if(s.selected.includes(id)){
  const removed=s.selected.filter(other=>pathTo(other).includes(id));
  return {state:{...s,selected:s.selected.filter(n=>!removed.includes(n))},removed,added:[]};
 }
 const q=quote(s,id);if(!q.affordable)return {state:s,error:'Не хватает '+(q.cost-summary(s).remaining)+' очк. для всей цепочки.'};
 return {state:{...s,selected:[...s.selected,...q.ids]},removed:[],added:q.ids};
}
function withBudget(state,value){const s=normalize(state);if(!Number.isInteger(value)||value<0||value>MAX_BUDGET)return {state:s,error:'Бюджет: целое число от 0 до '+MAX_BUDGET+'.'};if(value<summary(s).spent)return {state:s,error:'Уже выбрано на '+summary(s).spent+' очк. Сначала убери часть улучшений.'};return {state:{...s,budget:value}};}
const api={MAX_BUDGET,nodes,byId,cost,pathTo,normalize,summary,quote,toggle,withBudget};
if(typeof module==='object'&&module.exports)module.exports=api;else root.MidwayExchangeModel=api;
})(typeof globalThis!=='undefined'?globalThis:this);
