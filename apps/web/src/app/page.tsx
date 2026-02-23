import Link from "next/link";

export default function HomePage() {
  return (
    <main>
      <section className="card">
        <h1>AI SmartWork Platform</h1>
        <p className="small">Advanced MVP: RAG + agent workflows + prompt security</p>
        <div style={{ display: "flex", gap: "0.75rem", marginTop: "1rem" }}>
          <Link href="/login">Login</Link>
          <Link href="/register">Register</Link>
          <Link href="/dashboard">Dashboard</Link>
          <Link href="/studio">Studio</Link>
        </div>
      </section>
    </main>
  );
}
