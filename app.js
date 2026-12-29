const $=id=>document.getElementById(id);
const iso=d=>d.toLocaleDateString("sv-SE",{timeZone:"Europe/Sofia"});
const add=(s,n)=>{const d=new Date(s+"T12:00:00Z");d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10)};
const today=iso(new Date()), dow=new Date(today+"T12:00:00Z").getUTCDay();
const sat=dow===0?add(today,-1):add(today,6-dow);
const ranges={"Всички":[today,"9999"],"Днес":[today,today],"Утре":[add(today,1),add(today,1)],"Уикенд":[sat<today?today:sat,add(sat,1)]};
let events=[],when="Всички";

function csv(t){const rows=[[]];let f="",q=false;
  for(let i=0;i<t.length;i++){const c=t[i];
    if(q){if(c=='"'&&t[i+1]=='"'){f+='"';i++}else if(c=='"')q=false;else f+=c}
    else if(c=='"')q=true;else if(c==","){rows.at(-1).push(f);f=""}
    else if(c=="\n"){rows.at(-1).push(f);f="";rows.push([])}else if(c!="\r")f+=c}
  rows.at(-1).push(f);
  const h=rows.shift().map(x=>x.trim().replace(/^\uFEFF/,""));
  return rows.map(r=>Object.fromEntries(h.map((k,i)=>[k,(r[i]||"").trim()])));}

function el(tag,text){const e=document.createElement(tag);if(text)e.textContent=text;return e}

function render(){
  const [from,to]=ranges[when],q=$("q").value.toLowerCase(),c=$("cat").value;
  const found=events.filter(e=>(e.end||e.date)>=from&&e.date<=to&&(!c||e.category===c)&&(e.title+" "+e.venue).toLowerCase().includes(q));
  $("list").replaceChildren(...found.map(e=>{const a=el("article");
    a.append(el("h3",e.title),el("small",[e.date.split("-").reverse().join("."),e.time,e.venue,e.price,e.category].filter(Boolean).join(" · ")));
    if(/^https?:/.test(e.url)){const l=el("a","Подробности");l.href=e.url;l.target="_blank";l.rel="noopener";a.append(el("br"),l)}
    return a}));
  if(!found.length)$("list").append(el("p","Няма намерени събития."));
}

async function load(){
  const get=u=>fetch(u,{cache:"no-store"}).then(r=>{if(!r.ok)throw Error(u);return r});
  const [auto,manual]=await Promise.all([
    get("data/events.json").then(r=>r.json()).catch(()=>[]),
    get(SHEET_CSV).then(r=>r.text()).then(csv).catch(()=>[])]);
  const hidden=new Set(manual.filter(e=>e.hide).map(e=>e.url));
  const own=manual.filter(e=>!e.hide&&e.title&&/^\d{4}-\d\d-\d\d$/.test(e.date));
  const ownUrls=new Set(own.map(e=>e.url).filter(Boolean));
  events=[...own,...auto.filter(e=>!hidden.has(e.url)&&!ownUrls.has(e.url))]
    .sort((a,b)=>(a.date+a.time).localeCompare(b.date+b.time));
  $("cat").replaceChildren(new Option("Всички категории",""),...[...new Set(events.map(e=>e.category).filter(Boolean))].sort().map(x=>new Option(x)));
  render();
}
for(const n in ranges){const b=el("button",n);if(n===when)b.className="on";
  b.onclick=()=>{when=n;document.querySelectorAll("button").forEach(x=>x.classList.toggle("on",x===b));render()};$("when").append(b)}
$("q").oninput=$("cat").onchange=render;
load();
