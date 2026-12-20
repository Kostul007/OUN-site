
const $ = (selector, root=document) => root.querySelector(selector);
const fmt = new Intl.NumberFormat('uk-UA');
const dateFmt = new Intl.DateTimeFormat('uk-UA', {dateStyle:'medium',timeStyle:'short',timeZone:'Europe/Warsaw'});
const LIVE = 'https://manager-oun.pp.ua/oun-site-data/';
const make = (tag,text='',cls='') => {
  const node=document.createElement(tag); node.textContent=text;
  if (cls) node.className=cls; return node;
};
const label = (n) => Number.isInteger(n) && n >= 0 ? fmt.format(n) : '—';
const validCount = (n) => Number.isInteger(n) && n >= 0 && n <= 50;
const time = (d) => dateFmt.format(new Date(d)) + ' за Варшавою';

async function readJson(url, wait=3500) {
  try {
    const response=await fetch(url,{cache:'no-cache',credentials:'omit',signal:AbortSignal.timeout(wait)});
    if (response.ok) return await response.json();
  } catch { /* A dated copy is used when the data source is unavailable. */ }
  return null;
}
async function feed(file, ready) {
  const saved=readJson(file);
  const remote=await readJson(LIVE+file,1900);
  const age=Date.now()-Date.parse(remote?.updated);
  if (age>=-300000 && age<=75*60000 && ready(remote)) return {data:remote,live:true};
  const data=await saved;
  return {data:ready(data)&&Number.isFinite(Date.parse(data.updated))?data:null,live:false};
}
function pair(label,value) {
  const div=make('div'); div.append(make('dt',label),make('dd',value)); return div;
}
function townHall(clan) {
  return Number.isInteger(clan.minTownHall) ? 'Від ТХ '+clan.minTownHall : 'Уточнити в клані';
}
function hallBadge(clan) {
  const badge=make("span",townHall(clan),"hall-chip");
  if (Number.isInteger(clan.minTownHall) && clan.minTownHall >= 1 && clan.minTownHall <= 30) {
    const icon=make("img","","hall-icon");
    icon.src="assets/townhalls/townhall_"+clan.minTownHall+".png";
    icon.alt=""; icon.width=35; icon.height=35; icon.decoding="async";
    icon.addEventListener("error",()=>icon.remove(),{once:true});
    badge.prepend(icon);
  }
  return badge;
}
function applicationLink(clan,selectedHall) {
  const url=new URL("https://t.me/kostul007");
  url.searchParams.set("text",["Привіт! Хочу вступити до клану "+clan.name+".","Мій ТХ: "+(selectedHall||"___"),"Тег гравця: ___","Цікавить: КВ / ЛВК / спокійна гра."].join("\n"));
  return url.href;
}
function addProof(card,clan,data) {
  const proof=$(".clan-proof",card);
  const war=clan.warExample;
  const dated=Date.parse(war?.date);
  const age=Date.now()-dated;
  if (Number.isFinite(dated) && age>=0 && age<21*86400000 && Number.isInteger(war.ours) && Number.isInteger(war.theirs)) {
    const stamp=make("time",new Intl.DateTimeFormat("uk-UA",{day:"2-digit",month:"2-digit",timeZone:"UTC"}).format(dated));
    stamp.dateTime=war.date;
    proof.replaceChildren(make("span","КВ · "),stamp,make("strong",war.result+" "+war.ours+":"+war.theirs+" ★"));
  } else if (Number.isInteger(data?.warWins) && data.warWins>=0) {
    proof.replaceChildren(make("span","Перемоги в КВ"),make("strong",label(data.warWins)));
  } else { proof.hidden=true;return; }
  proof.hidden=false;
}
function hookFinder(clans,cards) {
  const select=$("#finder-th");
  for(let n=8;n<=19;n++){ const o=make("option","ТХ "+n);o.value=String(n);select.append(o); }
  function show() {
    const level=Number(select.value);
    let count=0;
    clans.forEach((clan,i)=>{
      const card=cards[i];
      card.hidden=Boolean(level && level<clan.minTownHall);
      if(!card.hidden) count++;
      $(".join-link",card).href=applicationLink(clan,level);
    });
    $("#finder-status").textContent=!level?"Показано всі клани. Обери свій ТХ, щоб звузити вибір.":
      !count?"Для ТХ "+level+" поки немає клану за цими вимогами. Можна повернутися до всіх карток.":
      "За вимогою до ТХ підходить: "+count+" із "+clans.length+". Перевір стиль гри й вільні місця.";
  }
  select.addEventListener("change",show);show();$("#підбір").hidden=false;
}
function makeCard(clan,i) {
  const card=$('#clan-card').content.firstElementChild.cloneNode(true);
  card.id='клан-'+clan.art;
  card.style.setProperty('--accent',clan.color);
  const art=$('.clan-art',card);
  art.classList.add('art-'+clan.art);
  $('use',art).setAttribute('href','#art-'+clan.art);
  $('.card-kicker',card).textContent='Клан '+String(i+1).padStart(2,'0');
  const name=$('h3',card); name.textContent=clan.name;
  if (Number.isInteger(clan.minTownHall)) name.after(hallBadge(clan));
  $('svg text',card).textContent=clan.name.match(/\p{L}/u)?.[0]??'?';
  $('.clan-focus',card).textContent=clan.focus||'';
  $('.desc',card).textContent=clan.pitch;
  addProof(card,clan,null);
  const story=$('#story-'+clan.tag.slice(1));
  if (story) $('.story-body',card).append(story.content.cloneNode(true));
  else $('.story',card).hidden=true;
  const code=$('code',card); code.textContent=clan.tag;
  $('.game-link',card).href='https://link.clashofclans.com/uk?action=OpenClanProfile&tag='+encodeURIComponent(clan.tag);
  $('.game-link',card).setAttribute('aria-label','Відкрити '+clan.name+' у Clash of Clans');
  const copy=$('.copy',card); copy.setAttribute('aria-label','Копіювати тег '+clan.name);
  copy.addEventListener('click',async()=>{
    const notice=$('.copy-status',card);
    try { await navigator.clipboard.writeText(clan.tag); notice.textContent='Скопійовано'; }
    catch {
      const selection=window.getSelection();
      if (selection) {
        const range=document.createRange(); range.selectNodeContents(code);
        selection.removeAllRanges(); selection.addRange(range);
      }
      notice.textContent='Скопіюй тег вручну';
    }
  });
  $('.join-link',card).setAttribute('aria-label','Хочу вступити до '+clan.name+' у Telegram');
  $('#cards').append(card); return card;
}
function addCompare(clan) {
  const card=make('article','','compare-card');
  card.style.setProperty('--accent',clan.color);
  const list=make('dl');
  const hall=pair('Мінімальний ТХ','');
  $('dd',hall).append(hallBadge(clan));
  list.append(hall,pair('КВ і ЛВК',clan.war),pair('Telegram',clan.telegram));
  card.append(make('h3',clan.name),list); $('#compare-grid').append(card);
}
function profile(card, data) {
  const stats=$('.stats',card);
  const league=pair('Ліга ЛВК',data?.warLeague||'—');
  const value=$('dd',league);
  const leagueMatch=/^(Bronze|Silver|Gold|Crystal|Master|Champion|Titan) League (I{1,3})$/.exec(data?.warLeague);
  if (leagueMatch) {
    value.className='league-value';
    const icon=make('img','','league-icon'); icon.alt=''; icon.width=26; icon.height=26;
    icon.src='https://assets.clashk.ing/leagues/cwl/'+leagueMatch[1].toLowerCase()+'_league_'+leagueMatch[2].length+'.png';
    icon.addEventListener('error',()=>icon.remove(),{once:true}); value.prepend(icon);
  }
  const members=data?.members;
  stats.replaceChildren(league,pair('Вільні місця',validCount(members)?fmt.format(50-members):'—'));
  if (!data) return;
  if (typeof data.badge==='string' && data.badge.startsWith('https://api-assets.clashofclans.com/badges/')) {
    const img=$('.badge img',card);
    img.addEventListener('load',()=>{
      $('.badge svg',card).setAttribute('hidden',''); img.hidden=false;
    },{once:true}); img.src=data.badge;
  }
  if (validCount(members)) {
    $('.count',card).textContent=members+' / 50 гравців'+(Number.isInteger(data.level)?' · рівень '+data.level:'');
    $('.bar span',card).style.width=members*2+'%'; $('.occupancy',card).hidden=false;
  }
}
function players(clans, cards, entry) {
  const capacity=50 * clans.length;
  $('#total-capacity').textContent='гравців із '+capacity+' місць';
  cards.forEach((card,i)=>{ const clan=clans[i], data=entry.data?.clans?.[clan.tag]; profile(card,data); addProof(card,clan,data); });
  if (!entry.data) {
    $('#players-note').textContent='Дані про склад поки недоступні.';
    return;
  }
  const counts=clans.map(c=>entry.data.clans[c.tag].members);
  const total=counts.reduce((sum,n)=>sum+n,0);
  $('#total-number').textContent=label(total);
  $('#hero-total strong').textContent=label(total);
  if (!entry.live) $('#hero-total-label').textContent='гравців · за останніми даними';
  $('#hero-total').hidden=false;
  clans.forEach((clan,i)=>{
    const segment=make('span');
    segment.style.width=100*counts[i]/capacity+'%';
    segment.style.backgroundColor=clan.color;
    $('#segments').append(segment);
    const li=make('li');
    const swatch=make('span','','swatch'); swatch.style.setProperty('--swatch',clan.color);
    swatch.setAttribute('aria-hidden','true');
    li.append(swatch,document.createTextNode(clan.name),make('strong',label(counts[i])));
    $('#legend').append(li);
  });
  $('#segments').hidden=false;
  $('#players-note').textContent=(entry.live?'Оновлено: ':'Останні доступні дані: ')+time(entry.data.updated);
}
function rankings(clans, entry) {
  const aliases=new Map();
  for (const clan of clans) {
    const row=entry.data?.clans?.find(x=>x.tag===clan.tag);
    for(const name of [clan.name,row?.name]) if(name) aliases.set(String(name).trim().toLowerCase(),clan.name);
  }
  for(const [id,key] of [['panel-donors','topDonors'],['panel-trophies','topTrophies']]) {
    const list=$('#'+id);
    const rows=(entry.data?.[key]??[]).filter(row=>aliases.has(String(row?.clan).trim().toLowerCase())&&Number.isInteger(row?.value)).slice(0,10);
    if (!rows.length) list.append(make('li','Дані рейтингу недоступні.'));
    rows.forEach((row,i)=>{
      const li=make('li');
      const who=make('span',row.name||'—','who');
      who.append(make('small',aliases.get(String(row.clan).trim().toLowerCase())));
      li.append(make('span',String(i+1),'rank'),who,make('span',label(row.value),'val'));
      list.append(li);
    });
  }
  if (!entry.data) {
    $('#panel-updated').textContent='Рейтинг не завантажився. Спробуй пізніше.';
    return;
  }
  const perClan=entry.data.clans.map(c=>c.donations);
  if (perClan.every(n=>Number.isInteger(n)&&n>=0)) $('#panel-donations').textContent=label(perClan.reduce((a,b)=>a+b,0));
  $('#panel-updated').textContent=(entry.live?'Оновлено: ':'Останні доступні дані: ')+time(entry.data.updated);
}
const clans=await readJson('clans.json');
if (Array.isArray(clans)&&clans.length) {
  $('#clan-total').textContent=label(clans.length);
  $('#hero-title').firstChild.textContent=clans.length===3?'Три українські клани.':'Українські клани.';
  const cards=clans.map(makeCard);
  hookFinder(clans,cards);
  clans.forEach(addCompare);
  $('#cards-status').hidden=true;
  const coherentStats=(d)=>clans.every(c=>validCount(d?.clans?.[c.tag]?.members));
  const coherentPanel=(d)=>Array.isArray(d?.clans)&&d.clans.length===clans.length&&clans.every(c=>d.clans.some(row=>row.tag===c.tag))&&Array.isArray(d.topDonors)&&Array.isArray(d.topTrophies);
  await Promise.all([
    feed('stats.json',coherentStats).then(entry=>players(clans,cards,entry)),
    feed('panel.json',coherentPanel).then(entry=>rankings(clans,entry)),
  ]);
} else {
  $('#cards-status').textContent='Список кланів не завантажився. Онови сторінку.';
  $('#players-note').textContent='Дані про склад недоступні.';
  $('#panel-updated').textContent='Рейтинг недоступний.';
}
