import { NextResponse } from 'next/server';
function unavailable() { return NextResponse.json({success: false, error: {code: 'REWARDS_UNAVAILABLE', message: 'Verified rewards ledger unavailable.'}}, {status: 503}); }
export const GET = unavailable;
export const POST = unavailable;
