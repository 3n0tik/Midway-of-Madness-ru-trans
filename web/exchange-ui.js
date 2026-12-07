(function(){
'use strict';
const root=document.getElementById('exchange-root');if(!root)return;
const data=globalThis.MIDWAY_EXCHANGE,M=globalThis.MidwayExchangeModel,key='midway-helper-exchange-v1';
const E=(tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;};
let state;try{state=M.normalize(JSON.parse(localStorage.getItem(key)));}catch{state=M.normalize(null);}
let focusId=null,notice='',undo=[];
function commit(next,message){undo.push(JSON.parse(JSON.stringify(state)));if(undo.length>30)undo.shift();state=M.normalize(next);notice=message;save();render();}
function save(){try{localStorage.setItem(key,JSON.stringify(state));}catch{notice+=' Хранилище недоступно: план сохранится только до закрытия страницы.';}}
function render(){
 const s=M.summary(state);root.replaceChildren();
 const toolbar=E('div',null,'exchange-toolbar');const label=E('label','Доступно очков улучшения');const budget=E('input');budget.type='number';budget.min='0';budget.max=String(M.MAX_BUDGET);budget.step='1';budget.value=String(state.budget);budget.id='exchange-budget';label.htmlFor=budget.id;label.append(budget);toolbar.append(label);
 const meter=E('div',null,'exchange-budget-summary');meter.append(E('strong',s.spent+' / '+state.budget+' очк.'),E('span','Осталось '+s.remaining+' · выбрано '+s.count+' улучшений','muted'));toolbar.append(meter);
 const actions=E('div',null,'actions');const back=E('button','Отменить','secondary');back.type='button';back.id='exchange-undo';back.disabled=!undo.length;back.onclick=()=>{state=undo.pop();notice='Последнее изменение отменено.';save();render();};const clear=E('button','Сбросить план','secondary');clear.type='button';clear.id='exchange-clear';clear.disabled=!state.selected.length;clear.onclick=()=>commit({...state,selected:[]},'План очищен. Можно отменить.');actions.append(back,clear);toolbar.append(actions);root.append(toolbar);
 budget.onchange=()=>{const result=M.withBudget(state,budget.valueAsNumber);if(result.error){notice=result.error;render();}else if(result.state.budget!==state.budget)commit(result.state,'Бюджет обновлён.');document.getElementById('exchange-budget').focus({preventScroll:true});};
 const help=E('p','Нажми на нужное улучшение: предыдущие узлы цепочки добавятся вместе с ним. Повторный клик снимает узел и следующие за ним.','muted');root.append(help);
 const status=E('p',notice||'Укажи свой бюджет и собери план перед забегом.','muted');status.id='exchange-status';status.setAttribute('role','status');root.append(status);
 const grid=E('div',null,'exchange-grid');
 for(const track of data.tracks){const row=E('section',null,'exchange-track');const rowTitle=E('div',null,'exchange-track-title');rowTitle.append(E('h3',track.name),E('small',M.cost(track.nodes.filter(n=>state.selected.includes(n.id)).map(n=>n.id))+' / '+M.cost(track.nodes.map(n=>n.id))+' очк.','muted'));row.append(rowTitle);const strip=E('div',null,'exchange-nodes');
  for(const [index,node] of track.nodes.entries()){const selected=state.selected.includes(node.id);const q=M.quote(state,node.id);const button=E('button',null,'exchange-node');button.type='button';button.dataset.nodeId=node.id;button.dataset.state=selected?'selected':q.affordable?'available':'unaffordable';button.setAttribute('aria-pressed',String(selected));button.setAttribute('aria-label',node.name+'. '+node.description+' Стоимость узла '+node.cost+' очк.'+(selected?' Выбрано. Снять эту часть цепочки.':' Добавить путь за '+q.cost+' очк.'));button.title=node.name+' · '+node.description;button.append(E('span',String(index+1),'exchange-node-index'),E('strong',node.short),E('small',node.cost+' очк.'));button.onclick=()=>{focusId=node.id;const result=M.toggle(state,node.id);if(result.error){notice=result.error;render();}else commit(result.state,result.added.length?'Добавлено '+result.added.length+' улучшений.':'Снято '+result.removed.length+' улучшений.');root.querySelector('[data-node-id="'+node.id+'"]').focus({preventScroll:true});};strip.append(button);}
  row.append(strip);grid.append(row);
 }
 root.append(grid);
 const detail=E('section',null,'exchange-detail card');detail.id='exchange-detail';const node=M.byId.get(focusId);if(node){const q=M.quote(state,node.id);detail.append(E('span','УЛУЧШЕНИЕ','tag'),E('h3',node.name),E('p',node.description),E('p','Цена узла: '+node.cost+' очк. · '+(state.selected.includes(node.id)?'Уже в плане.':'Стоимость недостающей части пути: '+q.cost+' очк.'),'muted'));}else detail.append(E('h3','Выбери улучшение'),E('p','Здесь появятся его эффект и стоимость всей недостающей цепочки.','muted'));const trackIndex=data.tracks.findIndex(t=>t.nodes.some(n=>n.id===focusId));if(trackIndex>=0)grid.children[trackIndex].after(detail);else root.append(detail);
 const source=E('details');source.append(E('summary','Об игровых данных'));source.append(E('p','64 улучшения и связи взяты из игрового файла от '+data.snapshotDate+'. Сумма всех веток: '+M.cost(M.nodes.map(n=>n.id))+' очк. Магический узел «Область действия» стоит 4 очка. План хранится только в этом браузере и не покупает улучшения в Dota.'));
 const link=E('a','Описания бонусов в игровых файлах ↗');link.href=data.source.descriptions;source.append(link);root.append(source);
}
render();
})();
