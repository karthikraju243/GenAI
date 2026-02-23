"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { apiRequest, saveTokens } from "@/lib/api-client";

export default function RegisterPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("secret123");
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    try {
      const response = await apiRequest<{ access_token: string; refresh_token: string }>("/v1/auth/register", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      saveTokens(response);
      router.push("/dashboard");
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <main>
      <section className="card" style={{ maxWidth: 520, margin: "0 auto" }}>
        <h1>Register</h1>
        <form onSubmit={onSubmit} className="grid">
          <input value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" type="email" required />
          <input value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" type="password" required />
          <button type="submit">Create Account</button>
        </form>
        {error && <p className="small">{error}</p>}
        <p className="small">
          Already have an account? <Link href="/login">Sign in</Link>
        </p>
      </section>
    </main>
  );
}
