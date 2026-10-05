import { NextResponse } from "next/server";

export async function POST() {
  return NextResponse.json(
    {
      success: false,
      error: {
        code: "ASSISTANT_UNAVAILABLE",
        message:
          "The GreenVerse assistant is unavailable until a configured provider and reviewed knowledge source are connected.",
      },
    },
    { status: 503 },
  );
}
