import { NextResponse } from "next/server";
export const dynamic = "force-dynamic";
function unavailable() { return NextResponse.json({ success: false, error: { code: "PROVIDER_UNAVAILABLE", message: "This legacy integration is unavailable. Use authenticated GreenVerse services." } }, { status: 503 }); }
export const GET = unavailable;
export const POST = unavailable;
