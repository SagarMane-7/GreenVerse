import { NextResponse } from "next/server";

/**
 * The former implementation substituted sample plastic quantities when the
 * AI provider was missing. Returning an explicit unavailable response keeps
 * production output tied to real measurements and a documented methodology.
 */
export async function POST() {
  return NextResponse.json(
    {
      success: false,
      error: {
        code: "PLASTIC_CALCULATOR_UNAVAILABLE",
        message:
          "Plastic footprint provider is unavailable. No estimate is shown without measured inputs and a configured methodology.",
      },
    },
    { status: 503 },
  );
}
