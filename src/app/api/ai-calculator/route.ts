import { NextResponse } from "next/server";

/**
 * Carbon estimates require a configured provider and a defensible accounting
 * methodology. The legacy route returned invented sample values when Gemini
 * was unavailable, so it is intentionally unavailable until that integration
 * is implemented with persisted inputs and provenance.
 */
export async function POST() {
  return NextResponse.json(
    {
      success: false,
      error: {
        code: "CARBON_CALCULATOR_UNAVAILABLE",
        message:
          "Carbon calculator provider and methodology are unavailable. Use GreenVerse project evidence analysis or provide a configured accounting integration.",
      },
    },
    { status: 503 },
  );
}
