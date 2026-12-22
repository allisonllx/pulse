import MarketResearch from '@/components/MarketResearch';

export default function Page() {
  return <main>
    <header className="topbar">
      <a className="brand" href="/" aria-label="Pulse home">pulse.</a>
      <a className="scan-disclosure" href="/explore/">Explore recordings ↗</a>
    </header>
    <div className="scan-explorer">
      <h1>Market research</h1>
      <MarketResearch standalone/>
    </div>
  </main>;
}
