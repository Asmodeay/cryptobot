import React, { useEffect, useMemo, useRef, useState } from "react";
import { LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";

type Signal = { symbol:string; timeframe:string; side?:string; kind:string; confidence:number; price:number; generated_at:string };
type Order = { id?:number; symbol:string; side:string; qty:number; price:number; status:string; created_at:string; filled_at?:string; mode:string };

const WS_URL = (location.protocol === "https:" ? "wss://" : "ws://") + location.hostname + ":8000/ws";

export default function App() {
  const [signals, setSignals] = useState<Signal[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [equity, setEquity] = useState<{ts:number;equity:number}[]>([]);
  const wsRef = useRef<WebSocket|null>(null);

  useEffect(() => {
    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.type === "signal") setSignals((s) => [msg.data, ...s].slice(0,200));
      if (msg.type === "order") setOrders((o) => [msg.data, ...o].slice(0,200));
      if (msg.type === "equity") setEquity((e) => [...e, msg.data].slice(-500));
    };
    const keepalive = setInterval(() => ws.readyState===1 && ws.send("ping"), 15000);
    return () => { clearInterval(keepalive); ws.close(); };
  }, []);

  const start = async () => { await fetch("http://localhost:8000/api/start", {method:"POST"}); };
  const stop = async () => { await fetch("http://localhost:8000/api/stop", {method:"POST"}); };

  const equityFmt = equity.map(e => ({...e, time: new Date(e.ts).toLocaleTimeString()}));

  return (
    <div style={{fontFamily:"Inter, system-ui, sans-serif", padding:16, display:"grid", gap:16}}>
      <header style={{display:"flex", justifyContent:"space-between", alignItems:"center"}}>
        <h1 style={{margin:0}}>CryptoBot Dashboard</h1>
        <div style={{display:"flex", gap:8}}>
          <button onClick={start}>Start</button>
          <button onClick={stop}>Stop</button>
        </div>
      </header>

      <section style={{display:"grid", gridTemplateColumns:"2fr 1fr", gap:16}}>
        <div style={{padding:12, border:"1px solid #ddd", borderRadius:12}}>
          <h3>Equity</h3>
          <LineChart width={800} height={260} data={equityFmt}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="time" hide />
            <YAxis domain={["auto","auto"]} />
            <Tooltip />
            <Line type="monotone" dataKey="equity" dot={false} />
          </LineChart>
        </div>
        <div style={{padding:12, border:"1px solid #ddd", borderRadius:12}}>
          <h3>Recent Signals</h3>
          <div style={{maxHeight:260, overflow:"auto"}}>
            <table width="100%">
              <thead><tr><th>Time</th><th>Symbol</th><th>Kind</th><th>Side</th><th>Price</th><th>Conf</th></tr></thead>
              <tbody>
                {signals.map((s, i) => (
                  <tr key={i}>
                    <td>{new Date(s.generated_at).toLocaleTimeString()}</td>
                    <td>{s.symbol}</td><td>{s.kind}</td><td>{s.side||"-"}</td><td>{s.price.toFixed(2)}</td><td>{s.confidence.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section style={{padding:12, border:"1px solid #ddd", borderRadius:12}}>
        <h3>Orders</h3>
        <div style={{maxHeight:320, overflow:"auto"}}>
          <table width="100%">
            <thead><tr><th>ID</th><th>Time</th><th>Symbol</th><th>Side</th><th>Qty</th><th>Price</th><th>Status</th><th>Mode</th></tr></thead>
            <tbody>
              {orders.map((o, i) => (
                <tr key={i}>
                  <td>{o.id ?? "-"}</td>
                  <td>{new Date(o.created_at).toLocaleTimeString()}</td>
                  <td>{o.symbol}</td><td>{o.side}</td><td>{o.qty}</td><td>{o.price.toFixed(2)}</td><td>{o.status}</td><td>{o.mode}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <footer style={{opacity:0.7}}>Mode defaults to PAPER. Enable REAL only after thorough testing.</footer>
    </div>
  );
}