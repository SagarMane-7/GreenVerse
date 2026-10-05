"use client";

import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { getSupabase } from "@/lib/supabase";

export default function Signup() {
    const router = useRouter();
    const [name, setName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [status, setStatus] = useState("");
    const [loading, setLoading] = useState(false);

    async function onSubmit(e: React.FormEvent) {
        e.preventDefault();
        if (!name || !email || !password) {
            setStatus("All fields are required.");
            return;
        }
        if (password.length < 6) {
            setStatus("Password must be at least 6 characters.");
            return;
        }

        setLoading(true);
        setStatus("Creating account...");

        try {
            const { data, error } = await getSupabase().auth.signUp({
                email,
                password,
                options: {
                    data: { name },
                },
            });

            if (error) {
                setStatus(error.message);
                return;
            }

            if (data.user) {
                if (data.session) {
                    setStatus("Account created! Redirecting...");
                    router.push("/dashboard");
                } else {
                    setStatus("Account created! Please check your email to confirm, then login.");
                }
            } else {
                setStatus("Signup failed. Please try again.");
            }
        } catch (e: any) {
            setStatus(e.message || "An error occurred.");
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="min-h-screen flex flex-col items-center justify-center bg-zinc-950">
            <div className="text-center mb-8">
                <h1 className="text-3xl font-bold bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent">
                    GreenVerse
                </h1>
                <p className="text-zinc-500 text-sm mt-1">AI-based Digital Carbon Credit Verification and Validation System</p>
            </div>
            <form
                onSubmit={onSubmit}
                className="bg-zinc-900 p-8 rounded-2xl border border-zinc-800 shadow-lg w-96 flex flex-col gap-4"
            >
                <h2 className="text-2xl font-bold text-zinc-100">Sign Up</h2>
                <div>
                    <label className="text-sm text-zinc-400 block mb-1">Name</label>
                    <input
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        type="text"
                        placeholder="Your name"
                        className="w-full border p-3 rounded-lg border-zinc-700 bg-zinc-950 text-zinc-100 placeholder-zinc-600 focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 outline-none"
                        required
                    />
                </div>
                <div>
                    <label className="text-sm text-zinc-400 block mb-1">Email</label>
                    <input
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        type="email"
                        placeholder="you@example.com"
                        className="w-full border p-3 rounded-lg border-zinc-700 bg-zinc-950 text-zinc-100 placeholder-zinc-600 focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 outline-none"
                        required
                    />
                </div>
                <div>
                    <label className="text-sm text-zinc-400 block mb-1">Password</label>
                    <input
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        type="password"
                        placeholder="Min 6 characters"
                        className="w-full border p-3 rounded-lg border-zinc-700 bg-zinc-950 text-zinc-100 placeholder-zinc-600 focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 outline-none"
                        required
                    />
                </div>
                <button
                    type="submit"
                    disabled={loading}
                    className="bg-gradient-to-r from-emerald-600 to-cyan-600 hover:from-emerald-500 hover:to-cyan-500 disabled:opacity-50 text-white font-bold py-3 rounded-lg transition-all"
                >
                    {loading ? "Creating account..." : "Create Account"}
                </button>
                <p className="text-sm text-center text-zinc-400">
                    Already have an account?{" "}
                    <Link href="/login" className="text-emerald-400 hover:text-emerald-300">
                        Login
                    </Link>
                </p>
                {status && (
                    <p className={`text-xs text-center ${status.includes("created") ? "text-emerald-400" : "text-red-400"}`}>
                        {status}
                    </p>
                )}
            </form>
        </div>
    );
}
