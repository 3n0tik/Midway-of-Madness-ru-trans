(function(root){'use strict';
// Qualitative summaries from bundled Dota localization. Numbers with unresolved
// level placeholders are not invented. Priority order is editorial, not win-rate.
const souvenirNotes={
 'Napalm Array':'Снаряды Flak Cannon оставляют огненные следы. Поддерживает зачистку комнат через атаки.',
 'Nightsilver Glaive':'Атаки создают отскакивающие глефы. Помогает атакующей сборке задевать несколько врагов.',
 'Jaw of the Vile':'Даёт вампиризм и увеличивает максимальное здоровье за убийства. Вариант для устойчивости атакующей сборки.',
 "Slyrak's Heart":'Убийства позволяют временно принять облик дракона с атакой по площади, дополнительной дальностью и скоростью.',
 'Smoldering Soul':'Атаки накладывают Slow Burn, который зависит от зарядов Fiery Soul. Поддерживай заряды и продолжай атаковать.',
 'Brightest Core':'Light Strike Array выпускает снаряды, атакующие врагов на пути. Полезность зависит и от использования этой способности.',
 'Olympian Gauntlets':'Атаки могут выпускать цепную молнию с уроном от интеллекта. Учитывай частоту атак и свой интеллект.',
 'Drum Magazine':'Атаки во время Take Aim накапливают скорость атаки до конца его действия. Важны безопасная позиция и непрерывная стрельба.',
 'Gatling Core':'Атаки накапливают скорость атаки, а движение сбрасывает заряды. Бери, если можешь безопасно оставаться на месте.',
 "Commander's Warhorn":'Рано открывает Gladiators Unite и добавляет бойцов Stonehall. Их убийства дают награды способности союзникам.',
 'Stonehall Gauntlet':'Атаки могут запускать Moment of Courage; союзники также получают шанс контратаки. Работает через регулярные атаки команды.',
 'Bronze Legion Emblem':'Враги поблизости вызывают повторные Overwhelming Odds. Нужен контакт с группами противников.',
 'Pyrebrand':'Press the Attack обжигает врагов рядом с усиленной целью. Урон связан с её восстановлением здоровья.',
 "Captain's Wheel":'Рано открывает Ghostship и создаёт Torrent вокруг места его падения. Поддерживает контроль и урон в зоне корабля.',
 'Tiny Boat':'Torrent вызывает маленький Ghostship. Связывает частое применение Torrent с уроном и защитой корабля.',
 'Sea Legs':'Передвижение под X Marks the Spot оставляет Torrent. Имеет смысл, если используешь эту связку, а не только Ghostship.',
 'Claddish Cutlass':'Добавляет заряды Tidebringer и бонусы за задетых врагов. Альтернатива для смещения акцента на атаки.',
 'Raging Rotor':'Позволяет применять Counter Helix за ману и запускать серию вращений. Учитывай расход маны и выживаемость в толпе.',
 "Rigwarl's Backplate":'Снижает урон с боков и сзади и выпускает Quill Spray. Помогает выдерживать давление рядом с врагами.',
 'Bloody Banner':"Продлевает область Berserker's Call и усиливает взаимодействие спровоцированных атак с Counter Helix.",
 'Fishing Pole':'Блокирует физический урон от атак и даёт сильное развеивание после полученного урона. Защитный вариант передней линии.',
 'Seed Repeater':'Обычные атаки могут выпускать Acorn Shot. Поддерживает маршрут через частые атаки и отскоки.',
 'Conifer Caltrops':'Движение под Scurry сажает деревья, которые выпускают Acorn Shot. Требует использовать мобильность героя.',
 "Bandit's Net":'Bushwhack сажает дерево, а посаженные деревья становятся повторяющимися ловушками. Вариант для контроля зоны.',
 "Veilwalker's Shroud":'Рано открывает Pierce the Veil, даёт полёт и продлевает его убийствами. Помогает поддерживать окно усиления.',
 'Deadeye Flintlocks':'Выстрелы Gunslinger получают рикошет Dead Shot. Для эффекта требуется изученный Dead Shot.',
 'Warped Saw':'Рано открывает Chakram и даёт отдельный Twisted Chakram. Прямо расширяет выбранный маршрут через пилы.',
 'Barbed Plate':'Заряды Reactive Armor создают миниатюрные чакрамы. Связывает пребывание рядом с врагами с уроном Chakram.',
 'Nishai Totem':'Применения способностей оглушают ближайших врагов; убитые способностями враги отбрасываются и задевают других.',
 'Whirlwind Rig':'Timber Chain вызывает Whirling Death при сцеплении и прибытии. Для пользы нужны обе способности, а не только Chakram.',
 "Ishkafel's Kaleidoscope":'Позволяет ставить Ion Shell на землю и замедляет врагов внутри оболочек. Помогает удерживать область у передней линии.',
 'Pocket Mirror':'После раннего открытия Wall of Replica применения заклинаний создают иллюзию героя. Подходит для частых заклинаний.',
 'Explosive Boots':'Передвижение оставляет мины, снижающие сопротивление магии задетых врагов. Учитывай безопасный маршрут движения.',
 'Frostburn Skull':'Магический и чистый урон накладывают обморожение с замедлением и уроном от интеллекта. Поддерживает частые попадания.',
 'Spiteblood Gland':'Рано открывает Noxious Plague, отвечает чумой на потерю здоровья и снижает урон от поражённых ею врагов.',
 'Miasma Fang':'Смерть врага под Venomous Gale вызывает Poison Nova и снижает сопротивление магии. Нужна активная работа через Gale.',
 'Nesting Urn':'Новая Plague Ward поглощает соседние тотемы в усиленный. Прямой выбор для маршрута через тотемы.',
 'Ultimyr Hellchains':'Отрицательные эффекты связывают врагов Fatal Bonds, распределяя часть вашего урона между связанными целями.',
 'Hypnotic Salts':'Рано открывает Battle Trance; убийства продлевают его действие. Помогает сохранять окно непрерывных атак.',
 'Rage Band':'Сохраняет часть Fervor при смене цели и выпускает атаки после её смерти. Смягчает переключение между врагами.',
 "Yurnero's Katana":'Добавляет критические удары с масштабированием от ловкости и периодический Swiftslash. Вариант для атакующей сборки.',
 'Aziyog Scythe':'Убийства увеличивают дальность прорубающего урона ближних атак. Полезность зависит от атак в ближнем бою.',
 'Arctic Coat':'Рано открывает Freezing Field и позволяет двигать область поля, оставаясь на месте. Продумай защищённую позицию героя.',
 'Miniature Igloo':'Позволяет применять Frostbite на союзников для лечения и ответного обморожения атакующих врагов.',
 'Frosty Locket':'Убирает ограничение дальности Crystal Nova и даёт союзникам в области барьер. Поддержка команды через Nova.',
 'Chilling Cane':'После изучения Arcane Aura позволяет усилить урон заклинаний ценой повышенного расхода маны. Проверь запас восстановления.',
 'Dimensional Blade':'Рано открывает Astral Step; следующая атака после него наносит разрез с метками Step. Нужны и перемещения, и атаки.',
 'Aether Echoes':'Телепортации оставляют Aether Remnant в начале и конце пути. Для эффекта требуется изученный Aether Remnant.',
 'Reverberating Gloves':'Барьер Resonant Pulse даёт скорость атаки, пока держится. Вариант для сочетания защиты и атак.',
 "Aggron's Lucky Tibia":'После применения способность может обновиться. Поддерживает частое использование заклинаний, но срабатывание случайно.',
 'Resonant Uchigatana':'Расширяет Echo Slash и добавляет обратное эхо удара. Дополняет Falcon Rush, только если используешь Echo Slash.',
 "Kraw's Old Faithful":'Связывает Grappling Claw с вампиризмом и образами Raptor Dance. Для эффекта важно пользоваться Claw.',
 "Azwraith's Spear":'Атаки могут создавать атакующие иллюзии. Вариант для сборки, которая постоянно атакует.',
 'Stomping Metronome':'Рано открывает Amphibian Rhapsody. Попадания в такт песни вызывают Frogstomp — сохраняй ритм, чтобы связка работала.',
 'Frogling Flippers':'Усиливает урон Frogstomp в зависимости от силы Largo. Прямо поддерживает выбранную способность.',
 'Swan Song Score':'Смерть врага с оставшимся уроном Croak of Genius вызывает взрыв. Полезно, если команда использует эту связку.',
 'Circlet of the Omniscience':'Исцеление наносит магический урон врагам рядом с целью. Бонусное восстановление здоровья тоже учитывается.',
 'Sunburst Quiver':'Рано открывает Solar Flare и усиливает атаки Mirana и союзников на время его действия. Согласуйте окно общего урона.',
 'Moonstrider Saddle':'Защищает Mirana во время Leap и даёт союзникам бонусы после приземления. Вариант для спасения и поддержки.',
 "Starcaller's Sight":'Превращает Starstorm в поддерживаемую бомбардировку области. Это отдельный акцент, требующий безопасной позиции.',
 'Spread Shooter':"Lil' Shredder атакует дополнительные цели. Прямо усиливает зачистку выбранной серией атак.",
 'Dragon Shells':'Добавляет заряды Scatterblast и связывает его с магмой Mortimer Kisses. Требует учитывать эту способность в ротации.',
 'Tempest Wraps':'Рано открывает Unleash. Комбо ускоряют Marci, а попавшие импульсы сокращают перезарядки остальных способностей.',
 'Springstep Boots':'Приземление Rebound даёт серию Fury либо продлевает уже активный Unleash. Используй связку с прыжком.',
 'Royal Escort Sash':'Превращает Bodyguard в ауру с общим барьером. Союзники рядом могут восполнять его уроном по капитанам.',
 'Bombastic Ordnance':'Рано открывает Proximity Mines; приближение Techies взрывает мину и перемещает героя вперёд. Учитывай направление прыжка.',
 'Cluster Charge':'Sticky Bomb после взрыва выпускает дополнительные бомбы. Усиливает эту способность, а не сами Proximity Mines.',
 'Spare Coil':'Усиливает Reactive Tazer и позволяет ставить катушку на землю. Дополнительный способ удерживать зону.',
 'Keen Beacon':'Частые применения заклинаний разбрасывают ракетные турели с уроном от интеллекта. Нужен ресурс на постоянные применения.',
 'Rocket Rig':'Продлевает Rocket Barrage и позволяет применять его на союзника или землю. Поддерживает запасной маршрут через ракеты.',
 'Splintered Bolt':'Рано открывает Laguna Blade, усиливает её и добавляет удары по целям перед Lina. Прямой выбор магического маршрута.',
 'Sawed-off Barrel':'Позволяет активно применять Headshot, атакуя врагов в конусе с отбрасыванием. Поддерживает маршрут через Headshot.',
 'Autocannon':'Рано открывает Mortimer Kisses; во время него автоматически применяется Scatterblast по ближайшему врагу.',
 'Sugarsnaps':'Firesnap Cookie лечит цель и ускоряет после приземления. Ситуативная помощь с выживаемостью и перемещением.'
};
function normalized(value){return String(value||'').replace(/[’‘]/g,"'").trim().toLowerCase();}
function plans(data,hero){return data.filter(g=>g.hero===hero);}
function entryFor(name,kind,entries=[]){return entries.find(e=>e.category===kind&&(normalized(e.english)===normalized(name)||normalized(e.name)===normalized(name)));}
function souvenirReason(name){return Object.prototype.hasOwnProperty.call(souvenirNotes,name)?souvenirNotes[name]:'Есть в игровом пуле героя. Сравни эффект с тем, чего сейчас не хватает сборке.';}
function options(g,kind){
 if(!g)return [];
 if(kind==='souvenir')return g.souvenirs.map((name,i)=>({name,rank:i+1,stage:i===0?'Основа маршрута':'Приоритет маршрута',reason:souvenirReason(name)}));
 if(kind==='augment')return g.augments.map((name,i)=>({name,rank:i+1,stage:'Примочка',reason:'Усиливай '+g.skill+': '+name.toLowerCase()+'. '+g.note}));
 if(kind!=='item')return [];
 return [...g.early.map(name=>({name,rank:0,stage:'Старт',reason:'Ранний компонент маршрута. Покупай, если он ведёт к доступному предмету и сейчас нужен.'})),{name:g.boots,rank:1,stage:'Обувь',reason:'Обувь выбранного маршрута. Учитывай уже купленные компоненты.'},...g.core.map((name,i)=>({name,rank:i+2,stage:i===0?'Первый ключевой слот':'Основной маршрут',reason:(i===0?'Первый ключевой предмет. ':'Следующая цель закупки. ')+g.note})),...g.alternatives.map((a,i)=>({name:a.name,rank:20+i,stage:'По ситуации',reason:a.when}))].filter((x,i,a)=>a.findIndex(y=>y.name===x.name)===i);
}
function rankOffers(g,kind,offered,owned=[]){const own=new Set(owned),selected=new Set(offered);return options(g,kind).filter(x=>selected.has(x.name)&&!own.has(x.name)).sort((a,b)=>a.rank-b.rank);}
function nextCore(g,owned=[],context){const own=new Set(owned);return g.core.find(n=>!own.has(n)&&(!context?.pools||context.pools.status(g.hero,n,'item',context.entries)!=='absent'))||null;}
function offerChoices(g,kind,context={}){
 const entries=context.entries||[],pools=context.pools;
 const result=options(g,kind).map(x=>({...x,entry:entryFor(x.name,kind,entries),availability:pools&&kind!=='augment'?pools.status(g.hero,x.name,kind,entries):null}));
 if(kind==='souvenir'&&pools){const hero=pools.data.heroes[g.hero];const ids=new Set([...(hero?.souvenirs||[]),...(hero?.flexSouvenirs||[])]);for(const entry of entries){if(entry.category!=='souvenir'||!ids.has(pools.souvenirId(entry))||result.some(x=>normalized(x.name)===normalized(entry.english)))continue;result.push({name:entry.english,entry,rank:null,stage:'В пуле, без приоритета',reason:souvenirReason(entry.english),availability:pools.status(g.hero,entry.english,kind,entries)});}}
 return result.filter(x=>kind==='augment'||(kind==='souvenir'?['main','flex'].includes(x.availability)||!pools:x.availability!=='absent'));
}
function compareOffers(g,kind,offered,owned=[],context={}){const selected=new Set(offered),own=new Set(owned);const choices=offerChoices(g,kind,context).filter(x=>selected.has(x.name)&&!own.has(x.name));return {ranked:choices.filter(x=>x.rank!==null).sort((a,b)=>a.rank-b.rank),unrated:choices.filter(x=>x.rank===null)};}
function groups(g,context){const choices=offerChoices(g,'souvenir',context);return {priority:choices.filter(x=>x.rank!==null),available:choices.filter(x=>x.rank===null)};}
function runAdvice(g,hero,mode='solo'){
 const v=hero?.values||[],support=v[4]>=3||g.id==='marci-alt',frontline=v[0]>=3;
 if(mode==='party')return support?'В пати согласуй, кого усиливаешь и кто удерживает врагов. Если союзники уже закрывают урон, не откладывай командную защиту ради личной сборки.':frontline?'В пати заранее обозначь момент входа. Удерживай врагов в области урона союзников и согласуй защитные покупки.':'В пати согласуй окно урона с контролем и защитой союзников. Если команда закрывает зачистку, можно раньше усилить урон по плотной цели.';
 return support?'С рандомами сначала найди союзника, с которым получается действовать вместе. Сохраняй ману и собственную выживаемость, чтобы помощь не обрывалась в середине комнаты.':frontline?'С рандомами не отрывайся от команды: входи, когда союзники могут наносить урон. Защитный слот важнее идеального порядка закупки.':'С рандомами сохраняй безопасную позицию и возможность пережить ошибку. Не рассчитывай на постоянное прикрытие; оцени защиту до очередного предмета на урон.';
}
function backstageAdvice(g,souvenir,context={}){const priorities=groups(g,context).priority,chosen=offerChoices(g,'souvenir',context).find(x=>x.name===souvenir);if(!chosen)return {title:'Помятыш: выбери основу',text:priorities.length?'Сначала сравни предложения с основой маршрута: '+priorities[0].name+'. Отмечай только те варианты, которые действительно предложила игра.':'Сравни предложенный сувенир с основной способностью и потребностями команды.'};return chosen.rank!==null?{title:'Помятыш: усиливать или менять?',text:'У тебя '+chosen.name+'. '+chosen.reason+' Если этот эффект уже помогает, сравни примочку для него с новым сувениром. Проверь, какой именно эффект улучшит предложение: примочка может быть случайной.'}:{title:'Помятыш: проверь направление',text:'У тебя '+chosen.name+'. Он есть в пуле героя, но не входит в приоритеты этого маршрута. Сравни фактический эффект с '+(priorities[0]?.name||g.skill)+'; смена сборки также может быть полезнее замены хорошего сувенира.'};}
// Shopping notes belong to the hero, so changing route never erases purchases.
function normalizeSession(raw,data){raw=raw&&typeof raw==='object'&&!Array.isArray(raw)?raw:{};const heroes=[...new Set(data.map(g=>g.hero))],hero=heroes.includes(raw.hero)?raw.hero:'gyrocopter';const guide=plans(data,hero).find(g=>g.id===raw.plan)||plans(data,hero)[0];const ownedByHero={};for(const id of heroes){const allowed=new Set(plans(data,id).flatMap(g=>options(g,'item').map(x=>x.name)));const incoming=raw.ownedByHero&&Array.isArray(raw.ownedByHero[id])?raw.ownedByHero[id]:[];ownedByHero[id]=[...new Set(incoming.filter(x=>typeof x==='string'&&allowed.has(x)))];}return {hero,plan:guide.id,mode:raw.mode==='party'?'party':'solo',ownedByHero};}
const api={plans,options,rankOffers,nextCore,entryFor,souvenirReason,offerChoices,compareOffers,groups,runAdvice,backstageAdvice,normalizeSession};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.MidwayGuideModel=api;
})(globalThis);
