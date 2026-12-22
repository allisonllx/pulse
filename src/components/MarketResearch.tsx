'use client';

import { useEffect, useState } from 'react';
import { safeUrl } from '@/lib/recording';
import { hasLocalScanService, scanApi } from '@/lib/scans';

const trials = {running:'Running clubs', blindboxes:'Blind boxes', coworking:'Coworking spaces'};
const topics = {matcha: 'Matcha', microdramas: 'Microdramas', travel: 'Capsule hotels & glamping', ...trials};
type Topic = keyof typeof topics;
type Search = {term:string; language:string; source:string; method:string; status:string; returned:number; added:number};
type Finding = {
  url:string; title:string; subject:string; basis:string; source:string; location:string;
  search:number; themes:Record<string,string>; date?:string;
  comments?: {status:string; sample:number; signals:Record<string,number>};
};
type Comparison = {subject:string; theme:string; references:Record<string,number[]>;
  examples:{market:string; word:string; index:number}[]};
type Report = {
  version:number; topic:Topic; latest:string; label:string;
  markets:Record<string,{name:string; items:Finding[]; searches:Search[]}>;
  comparisons:Comparison[];
  leads:{question:string; subject:string; examples:{market:string; label:string; index:number}[]}[];
  controls:{subject:string; markets:string[]; common:number; unique:number}[];
};

type Reference = {market:string; index:number; url:string};
type ReasonedPair = {subject:string; question:string; evidence:(Reference & {fact:string; reply?:boolean})[]};
type ReasonedReport = {version:number; topic:Topic; latest:string; findings:ReasonedPair[]};

function ReasonedExamples({report}:{report:Report}) {
  const [saved,setSaved] = useState<ReasonedReport>();
  useEffect(()=>{
    const abort = new AbortController();
    async function read() {
      const response=await fetch('/data/reasoning/'+report.topic+'.json',{cache:'no-store',signal:abort.signal});
      if(!response.ok)return;
      const data:ReasonedReport=await response.json();
      if(data.version!==1 || data.topic!==report.topic || data.latest!==report.latest)return;
      for(const pair of data.findings){
        if(pair.evidence.length!==2 || pair.evidence[0].market===pair.evidence[1].market
          || pair.evidence[0].url===pair.evidence[1].url)return;
        for(const e of pair.evidence){
          const item=report.markets[e.market]?.items[e.index];
          if(!item || item.url!==e.url || item.subject!==pair.subject || item.basis==='multiple places')return;
        }
      }
      if(!abort.signal.aborted)setSaved(data);
    }
    void read().catch(()=>{}); // Experiments are optional on old or refreshed reports.
    return ()=>abort.abort();
  },[report]);
  if(!saved || saved.topic!==report.topic || saved.latest!==report.latest)return null;
  return <section aria-label="Reasoning experiment">
    <h4>Reasoning first · Qwen 3.5 9B</h4>
    {saved.findings.length ? <>
      <p className="scan-method">Exploratory comparisons from saved excerpts. Each side has one source. These examples cannot establish national preferences.</p>
      {saved.findings.map(pair=><article key={pair.question}>
        <h4>{pair.question}</h4>
        {pair.evidence.map(e=>{
          const market=report.markets[e.market],item=market.items[e.index];
          return <p key={e.url} style={{lineHeight:1.7}}><strong>{market.name}</strong> · {e.fact}{' '}
            <a className="scan-disclosure" href={safeUrl(item.url)??undefined}
              title={item.title} target="_blank" rel="noopener noreferrer">{item.source}{e.reply?' reply in thread':''} ↗</a>
          </p>;
        })}
      </article>)}
    </> : <p className="scan-method">No comparison cleared the evidence checks on this sample.</p>}
    <h4>Original decision rules</h4>
  </section>;
}

type Insight = {
  headline:string; reading:string; caveat:string; test:string; subject:string;
  missed:number; links:number; singleLinkSensitive:boolean; singleSourceSensitive:boolean;
  evidence:(Reference & {note:string; comments:number; counter:boolean; retrieved:boolean})[];
};
type SemanticReport = {
  version:number; topic:Topic; latest:string; links:number; untagged:number; groups:number;
  searches:{question:string; subject:string; hits:(Reference & {reply:boolean})[]}[];
  checks:{note:string; refs:Reference[]}[];
  findings:Insight[];
};

type AutoReference = Reference & {measure:string; replies:number; sample:number};
type Side = {fact:string; refs:AutoReference[]};
type AutomaticFinding = {
  subject:string; question:string; reading:string; experiment?:string; shared:string[];
  sides:Side[]; removals:{market:string; alternative:Side[]}[];
  counter:(Reference & {fact:string})[];
};
type Sample = {links:number; attempts:number; threads:number; comments:number; matched:number; candidates:number;
  leads:number; repeated:number; robust:number; lost:string[][]};
type Validation = {baseline:Sample; extended:Sample; retained:number; groups:number;
  crossMarket:number; examples:Reference[][]};
type AutomaticReport = {topic:Topic; latest:string; version:number; findings:AutomaticFinding[]; validation?:Validation};

function DepthCheck({report, data}:{report:Report; data:Validation}) {
  const {baseline,extended}=data;
  return <section aria-label="Evidence depth">
    <h4>Phase 2 · Same searches, more replies</h4>
    <p className="scan-method">{extended.links} eligible links. Both samples use the same decision rules. The larger sample includes the smaller one.</p>
    <div className="scan-findings">
      {[baseline,extended].map((s,i)=><article key={i}>
        <span className="section-kicker">{i===0?'Original depth':'Extended sample'}</span>
        <div>{s.comments} replies from {s.threads} of {s.attempts} attempted threads</div>
        <div>{s.candidates} links passed semantic search · {s.matched} also passed the wording check</div>
        <div>{s.leads} cross-market {s.leads===1?'lead':'leads'}</div>
      </article>)}
    </div>
    <p className="scan-method">{baseline.leads>0 && data.retained+' of '+baseline.leads+' original leads retained. '}
      {extended.repeated} comparisons had at least two links per side in the extended sample. {extended.robust} also survived removing any one source type.</p>
    <details className="scan-log">
      <summary className="scan-disclosure">Inspect semantic groups · {data.crossMarket} of {data.groups} span multiple markets</summary>
      <p>These examples share wording or meaning. A group can contain recommendations, ads or replies with no clear difference between markets. Reply matches open the parent post.</p>
      {data.examples.map((group,n)=><div key={n}>
        <strong>Group {n+1}</strong>
        <ol>{group.map(e=>{
          const item=report.markets[e.market].items[e.index];
          return <li key={e.url}><strong>{e.market} · {item.source}</strong>
            <small><a href={safeUrl(e.url)??undefined} target="_blank" rel="noopener noreferrer">{item.title} ↗</a></small>
          </li>;
        })}</ol>
      </div>)}
    </details>
  </section>;
}

function AutomaticInsights({report}:{report:Report}) {
  const [saved,setSaved] = useState<AutomaticReport>();
  useEffect(()=>{
    const abort = new AbortController();
    async function load(){
      try {
        const response = await fetch('/data/insights/'+report.topic+'.json',{signal:abort.signal,cache:'no-store'});
        if(!response.ok)return;
        const data:AutomaticReport = await response.json();
        if(data.version!==1 || data.topic!==report.topic || data.latest!==report.latest)return;
        if(data.validation?.examples.flat().some(e=>report.markets[e.market]?.items[e.index]?.url!==e.url))return;
        for(const f of data.findings){
          if(f.sides.length!==2 || f.sides.some(side=>!side.refs.length))return;
          if(f.sides[0].refs[0].market===f.sides[1].refs[0].market)return;
          const allSides=[...f.sides,...f.removals.flatMap(r=>r.alternative)];
          if(allSides.some(s=>!s.refs.length || s.refs.some(e=>e.market!==s.refs[0].market)))return;
          for(const e of [...allSides.flatMap(s=>s.refs),...f.counter]){
            const item = report.markets[e.market]?.items[e.index];
            if(!item || item.url!==e.url || item.subject!==f.subject)return;
          }
        }
        if(!abort.signal.aborted)setSaved(data);
      } catch {
        // An older export can still serve the original research.
      }
    }
    void load();
    return ()=>abort.abort();
  },[report]);
  if(!saved || saved.latest!==report.latest)return null;
  return <section aria-label="Automatic insights">
    {saved.validation && <DepthCheck report={report} data={saved.validation}/>}
    <h4>Automatic insights · {saved.findings.length} {saved.findings.length===1?'lead':'leads'}</h4>
    <p className="scan-method">{saved.findings.length
      ? 'Pulse compares examples that match both the meaning and wording of a decision. Places describe the content. A thread counts once, even when several replies match.'
      : 'No comparison met the existing rules for planning, travel access, value or production. Other differences may exist in the sources below.'}</p>
    {saved.findings.map((f,i)=>{
      const refs=f.sides.flatMap(s=>s.refs);
      const thin=f.sides.filter(s=>s.refs.length===1).map(s=>report.markets[s.refs[0].market].name);
      const missed=refs.filter(e=>!Object.keys(report.markets[e.market].items[e.index].themes).length).length;
      return <article key={f.subject+f.question}>
        <h4>{f.subject} · {f.question}</h4>
        <p style={{lineHeight:1.6}}>{f.reading}</p>
        {saved.validation && <p className="scan-method">{saved.validation.extended.lost[i]?.length
          ? 'Removing any of these source types changes the result — '+saved.validation.extended.lost[i].join(', ')
          : 'The comparison survives removing each source type in turn.'}</p>}
        {f.counter.map(e=><p className="scan-method" key={e.url}>Counterexample · A source about {report.markets[e.market].name} also mentions {e.fact}.{' '}
          <a className="scan-disclosure" href={safeUrl(e.url)??undefined} target="_blank" rel="noopener noreferrer">Source ↗</a></p>)}
        <p className="scan-method">{thin.length>0 ? 'Depends on a single link for '+thin.join(' and ')+'. ' : 'Both sides retain evidence if one link is removed. '}
          {f.shared.length ? 'Both sides include '+f.shared.join(' and ')+'.' : 'Different source types could explain this contrast.'}</p>
        {f.experiment && <p style={{lineHeight:1.5}}>Suggested experiment · {f.experiment}</p>}
        <details className="scan-log">
          <summary className="scan-disclosure">Check automatic evidence · {saved.validation ? refs.length+' supporting links' : missed+' of '+refs.length+' links had no keyword theme'}</summary>
          {f.removals.map(r=><p key={r.market} className="scan-method">Without the {report.markets[r.market].name} link, {r.alternative.length
            ? <>the comparison shifts to {r.alternative.map(s=><a key={s.fact} className="scan-disclosure"
              target="_blank" rel="noopener noreferrer" href={safeUrl(s.refs[0].url)??undefined}>
              {report.markets[s.refs[0].market].name} · {s.fact} ↗　</a>)}</>
            : 'no pair remains for this question.'}</p>)}
          <ol>{refs.map(e=>{
            const item=report.markets[e.market].items[e.index];
            return <li key={e.url}>
              <strong>{e.market} · {item.source} · {e.replies?e.replies+' of '+e.sample+' sampled replies':'title or snippet'} {e.measure}</strong>
              <small><a href={safeUrl(e.url)??undefined} target="_blank" rel="noopener noreferrer">{item.title} ↗</a></small>
            </li>;
          })}</ol>
        </details>
      </article>;
    })}
  </section>;
}

function SemanticComparison({report}:{report:Report}) {
  const [saved,setSaved] = useState<SemanticReport>();
  useEffect(()=>{
    const abort = new AbortController();
    async function load() {
      try {
        const response = await fetch('/data/semantic/'+report.topic+'.json',{signal:abort.signal,cache:'no-store'});
        if (!response.ok) return;
        const data:SemanticReport = await response.json();
        if (data.version!==1 || data.topic!==report.topic || data.latest!==report.latest) return;
        const refs = [...data.findings.flatMap(f=>f.evidence), ...data.searches.flatMap(s=>s.hits),
          ...data.checks.flatMap(c=>c.refs)];
        if (refs.every(e=>report.markets[e.market]?.items[e.index]?.url===e.url) && !abort.signal.aborted)
          setSaved(data);
      } catch {
        // The keyword report can be used independently of an offline review.
      }
    }
    void load();
    return ()=>abort.abort();
  },[report]);
  if (!saved || saved.latest!==report.latest) return null;
  return <section aria-label="Semantic comparison">
    <p className="scan-method">Reviewed examples · {saved.links} single-market links · {saved.untagged} had no keyword theme. Local analysis found {saved.groups} groups of related passages. These comparisons were written after checking the saved snippets and comments. Places refer to content, and commenters’ locations are unknown.</p>
    {saved.searches.map(search=>{
      const lead = report.leads.find(l=>l.subject===search.subject);
      return <div key={search.subject}>
        <h4>{search.subject} · Keyword question</h4>
        <p>{lead?.question ?? 'No matching keyword question'}</p>
        <p className="scan-method">{lead?.examples.map(e=>e.market+' · '+e.label).join(' / ')}</p>
        {saved.findings.filter(f=>f.subject===search.subject).map(f=><article key={f.headline}>
          <h4>Reviewed insight · {f.headline}</h4>
          <p style={{lineHeight:1.55}}>{f.reading}</p>
          <p className="scan-method">{f.caveat}</p>
          <details className="scan-log">
            <summary className="scan-disclosure">Check evidence · {f.missed} of {f.links} supporting links had no keyword theme</summary>
            <p className="scan-method">{f.singleLinkSensitive
              ? 'Remove one key link and at least one side loses all support.'
              : f.singleSourceSensitive ? 'Both sides retain a link if any one is dropped. Removing one source type can erase a side.'
              : 'Both sides retain a link after dropping any one source type.'} Repeated coverage can describe the same event.</p>
            <ol>{f.evidence.map(e=>{
              const item=report.markets[e.market].items[e.index];
              return <li key={e.url}>
                <strong>{e.counter?'Counterexample · ':''}{report.markets[e.market].name} · {item.source}</strong>
                <a className="scan-disclosure" href={safeUrl(e.url)??undefined} target="_blank" rel="noopener noreferrer" title={item.title}>Original ↗</a>
                <small>{e.note}</small>
                <small>{e.comments>0 && e.comments+' sampled replies · '}{e.retrieved?'In semantic search':'Additional review'} · {Object.keys(item.themes).join(', ')||'No keyword theme'}</small>
              </li>;
            })}</ol>
            <p className="scan-method">Next test · {f.test}</p>
          </details>
        </article>)}
        <details className="scan-log">
          <summary className="scan-disclosure">Automatic semantic matches · {search.subject}</summary>
          <p className="scan-method">{search.question}</p>
          <p>Exploratory question chosen after looking at this sample. Up to four closest links per market. A reply match opens its parent thread. Some matches may be irrelevant.</p>
          <ol>{search.hits.map(e=>{
            const item=report.markets[e.market].items[e.index];
            return <li key={e.market+e.url}>
              <strong>{e.market} · {item.source}{e.reply?' · reply':''}</strong>
              <small><a href={safeUrl(e.url)??undefined} target="_blank" rel="noopener noreferrer">{item.title} ↗</a></small>
              <small>{Object.keys(item.themes).join(', ')||'No keyword theme'}</small>
            </li>;
          })}</ol>
        </details>
      </div>;
    })}
    {saved.checks.length>0 && <details className="scan-log">
      <summary className="scan-disclosure">What did Pulse group together without a question?</summary>
      <p className="scan-method">These groups kept the same members at three similarity settings. The notes explain what held up after checking the sources.</p>
      {saved.checks.map(c=><div key={c.note}>
        <p className="scan-method">{c.note}</p>
        {c.refs.map(e=><a key={e.url} className="scan-disclosure" href={safeUrl(e.url)??undefined}
          target="_blank" rel="noopener noreferrer">{report.markets[e.market].name} ↗　</a>)}
      </div>)}
    </details>}
    <h4>Original keyword report</h4>
  </section>;
}

function Evidence({report}: {report:Report}) {
  const [market, setMarket] = useState('');
  const [source, setSource] = useState('');
  const [theme, setTheme] = useState(report.comparisons.length ? '0' : '');
  const [threads, setThreads] = useState(false);
  const selected = theme === '' ? undefined : report.comparisons[Number(theme)];
  const markets = Object.entries(report.markets);
  const all = markets.flatMap(([code, group]) => group.items.map((item, index) => ({
    code, item, index, search:group.searches[item.search],
  })));
  const filtered = all.filter(({item, code, index}) =>
    (!market || market === code) && (!source || source === item.source)
    && (!selected || selected.references[code]?.includes(index))
    && (!threads || item.comments));
  const comments = all.reduce((sum,{item}) => sum + (item.comments?.sample ?? 0), 0);
  const reset = () => {setSource(''); setTheme(''); setMarket(''); setThreads(false);};
  return <>
    <p className="scan-method">Collected {new Date(report.latest).toLocaleDateString('en-GB',{timeZone:'Asia/Singapore'})} · {new Set(all.map(row=>row.item.url)).size} distinct links · {comments} comments after deduplication within threads. Search results may include older posts.</p>
    {Object.hasOwn(trials,report.topic) && <ReasonedExamples report={report}/>}
    <AutomaticInsights report={report}/>
    {!Object.hasOwn(trials,report.topic) && <SemanticComparison report={report}/>}
    {report.leads.map(lead=><div key={lead.subject}>
      <h4>{lead.question}</h4>
      <div className="scan-findings">
        {lead.examples.map(e=>{
          const group=report.markets[e.market], item=group.items[e.index];
          return <article key={e.market}>
            <span className="section-kicker">{group.name} · {e.label}</span>
            <a href={safeUrl(item.url)??undefined} target="_blank" rel="noopener noreferrer">{item.title} ↗</a>
            <small>{item.source} · {item.location}</small>
          </article>;
        })}
      </div>
    </div>)}
    {report.leads.length>0 && <p className="scan-method">These are examples from matched headlines. Use the evidence below to check whether a pattern extends beyond a single post.</p>}
    <div className="scan-world">
      {markets.map(([code,group])=><button type="button" key={code} aria-pressed={market===code}
        className={market===code?'selected':''} onClick={()=>setMarket(market===code?'':code)}>
        <span>{group.name}<small>{new Set(group.items.map(i=>i.source)).size} sources · all links</small></span>
        <strong>{group.items.length || '—'}</strong>
      </button>)}
    </div>
    {report.comparisons.length>0 ? <>
    <h4>What turns up across markets?</h4>
    <p className="scan-method">Choose a theme to see its sources. Counts show links with matching words in a title, caption or snippet. Repeated coverage of one event can inflate counts. Posts mentioning several markets stay outside the comparison. A missing market means insufficient evidence.</p>
    <div className="scan-recommendations">
      {report.comparisons.map((c,i)=><button key={i} type="button" aria-pressed={theme===String(i)}
        onClick={()=>{reset(); if(theme!==String(i))setTheme(String(i));}}>
        {theme===String(i) && '✓ '}{report.topic==='travel' && c.subject+' · '}{c.theme}
        <small>{Object.entries(c.references).map(([code,ids])=>code+' '+ids.length).join(' / ')}</small>
      </button>)}
    </div>
    </> : <h4>Browse the collected evidence</h4>}
    {selected && <div className="scan-log">
      <strong>Examples from the sample · {selected.theme}</strong>
      <ol>{markets.map(([code,group])=>{
        if(market && code!==market)return null;
        const examples=selected.examples.filter(e=>e.market===code);
        return <li key={code}><strong>{group.name}</strong>
          <span>{examples.length ? examples.map(e=>{
            const item=group.items[e.index];
            return <a className="scan-disclosure" key={e.index} href={safeUrl(item.url)??undefined}
              title={item.title} target="_blank" rel="noopener noreferrer">{e.word} ↗　</a>;
          }) : 'No matching evidence'}</span>
        </li>;
      })}</ol>
    </div>}
    <div className="scan-filters">
      <label>Source<select aria-label="Research source" value={source} onChange={e=>setSource(e.target.value)}>
        <option value="">All sources</option>
        {['web','instagram','reddit','tiktok','youtube'].map(s=><option key={s}>{s}</option>)}
      </select></label>
      <label><input type="checkbox" checked={threads} onChange={e=>{setThreads(e.target.checked);setTheme('');}}/>Sampled threads</label>
      <button type="button" onClick={reset}>Reset research filters</button>
    </div>
    <p role="status" className="scan-method">{market || 'All markets'} · {selected?.theme || 'All themes'} · {filtered.length} results. Place references describe the content. Commenters’ locations are unknown.</p>
    <div className="scan-findings" aria-label="Filtered evidence">
      {filtered.map(({item:i, code, search})=><article key={code+i.url}>
        <span className="section-kicker">{code} · {i.source} · {i.subject}</span>
        <a href={safeUrl(i.url) ?? undefined} target="_blank" rel="noopener noreferrer">{i.title} ↗</a>
        <p>{i.basis} · {i.location} · {search.term}</p>
        {i.comments && <div className="scan-method">{i.comments.status==='ok'
          ? [i.comments.sample+' distinct comments', ...Object.entries(i.comments.signals).map(([label,n])=>label+' '+n)].join(' · ')
          : 'Comments unavailable · '+i.comments.status}</div>}
        <div className="scan-evidence-labels">{Object.entries(i.themes).map(([label,hit])=><span key={label}>{label} · {hit}</span>)}</div>
      </article>)}
    </div>
    <details className="scan-log">
      <summary>Search coverage and English controls</summary>
      <p>Local searches use country settings and city or country terms. Indexed results are web listings. Social results come from platform search. Comment counts use a small set of multilingual keywords and can overlap.</p>
      {report.controls.map(c=><p key={c.subject}>“{c.subject}” in English · {c.common} of {c.unique} distinct URLs appeared in every control search across {c.markets.join(', ')}.</p>)}
      <ol>{markets.flatMap(([code,g])=>g.searches.map((s,j)=><li key={code+j}>
        <span>{code} · {s.source} · {s.method} · {s.language}</span>
        <strong>{s.status} · {s.returned} returned{s.source==='control'?'':' · '+s.added+' added'}</strong>
        <small>{s.term}</small></li>))}</ol>
    </details>
  </>;
}

function ResearchTopic({topic}:{topic:Topic}) {
  const [report,setReport] = useState<Report>();
  const [error,setError] = useState('');
  const [running,setRunning] = useState(false);
  const [attempt,setAttempt] = useState(0);
  const [count,setCount] = useState(0);
  const [analysing,setAnalysing] = useState(false);
  useEffect(()=>{
    const submitted=attempt>0;
    const abort = new AbortController();
    let timer:ReturnType<typeof setTimeout>;
    async function load() {
      let pending=false;
      try {
        const response = submitted
          ? await fetch(scanApi()+'/api/research/'+topic,{signal:abort.signal,cache:'no-store'})
          : await fetch('/data/research/'+topic+'.json',{signal:abort.signal,cache:'no-store'});
        if(!response.ok) throw new Error();
        const data=await response.json();
        if(abort.signal.aborted)return;
        if(submitted && data.status==='running'){
          setAnalysing(data.stage==='analysis');
          setCount(data.completed);
          pending=true;
          timer=setTimeout(load,2500);
          return;
        }
        const result=submitted?data.report:data;
        if(result?.version!==1 || result.topic!==topic || !result.markets || !Array.isArray(result.comparisons))throw new Error();
        setReport(result);
        setError(data.analysis==='unavailable'?'Saved the keyword report. Local insight generation was unavailable.':'');
      } catch {
        if(!abort.signal.aborted)setError(submitted?'Research interrupted. Check the worker and free quota.':'Saved report unavailable.');
      } finally {
        if(!abort.signal.aborted && submitted && !pending)setRunning(false);
      }
    }
    void load();
    return ()=>{abort.abort();clearTimeout(timer);};
  },[topic,attempt]);
  async function start() {
    setError('');
    setRunning(true);
    try{
      const r=await fetch(scanApi()+'/api/research',{method:'POST', headers:{'Content-Type':'application/json'},body:JSON.stringify({topic})});
      if(!r.ok)throw new Error();
      setAnalysing(false);setCount(0);setAttempt(n=>n+1);
    }catch{setRunning(false);setError('Start the local scan service or wait for the active scan to finish.');}
  }
  return <div className="scan-result">
    <div className="scan-result-heading"><h3>{topics[topic]}</h3>
      {hasLocalScanService() && <button type="button" className="scan-disclosure" disabled={running} onClick={start}>
        {running?(analysing?'Checking evidence locally…':'Collecting · '+count+' steps'):'Run today’s free research'}
      </button>}
    </div>
    {error && <p className="scan-error" role="alert">{error}</p>}
    {report ? <Evidence key={report.latest} report={report}/> : !error && <p role="status">Opening research…</p>}
  </div>;
}

export default function MarketResearch({standalone=false}:{standalone?:boolean}) {
  const [topic,setTopic] = useState<Topic>();
  useEffect(()=>{
    if(!standalone)return;
    const readHash=()=>{
      const id=window.location.hash.slice(1);
      setTopic(Object.hasOwn(topics,id) ? id as Topic : 'matcha');
    };
    readHash();
    window.addEventListener('hashchange',readHash);
    return ()=>window.removeEventListener('hashchange',readHash);
  },[standalone]);
  return <section aria-label="Market research">
    <div className="scan-recommendations">
      <span>COMPARE MARKETS · MONID</span>
      {(Object.keys(topics) as Topic[]).map(id=><button key={id} type="button" aria-pressed={id===topic}
        onClick={()=>{if(standalone)window.location.hash=id;else setTopic(id===topic?undefined:id);}}>{topics[id]}</button>)}
      {!standalone && <a className="scan-disclosure" href={'/research/#'+(topic??'matcha')}>Open research ↗</a>}
    </div>
    {topic && <ResearchTopic key={topic} topic={topic}/>}
  </section>;
}
