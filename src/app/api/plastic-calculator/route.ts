import { NextRequest, NextResponse } from 'next/server';
import { GoogleGenerativeAI } from '@google/generative-ai';

// Per-request lazy initialization to avoid build-time failures when env is missing
let genAI: any = null;

export const dynamic = 'force-dynamic';
export const maxDuration = 60;

function calculateDeterministicPlastic(query: string) {
  const n = query.toLowerCase();
  let total = 100;
  if (n.includes('manufacturing') || n.includes('factory')) total = 2000;
  if (n.includes('retail') || n.includes('store')) total = 500;
  return {
    industry: "Fallback Heuristic",
    subIndustry: "General",
    region: "Global",
    analysisNotes: "Deterministic heuristic calculation applied due to AI unavailability.",
    totalPlastic: total,
    singleUsePlastic: Math.round(total * 0.4),
    recyclablePlastic: Math.round(total * 0.5),
    hardToRecyclePlastic: Math.round(total * 0.1),
    plasticCreditsNeeded: total,
    confidence: 0.4,
    calculationMethod: "Keyword heuristic",
    recommendedCredits: [],
    reductionStrategies: [],
    explanation: "This is a deterministic fallback estimate generated because the AI model is currently unavailable."
  };
}

export async function POST(request: NextRequest) {
  try {
    // Lazy-init Gemini client for this request
    if (genAI === null) {
      const apiKey = process.env.GEMINI_API_KEY;
      if (apiKey) genAI = new GoogleGenerativeAI(apiKey);
    }

    // Safe boolean-only runtime diagnostics (do NOT log secrets)
    try {
      console.log('plastic-calculator: GEMINI_API_KEY present?', !!process.env.GEMINI_API_KEY);
      console.log('plastic-calculator: genAI initialized?', !!genAI);
    } catch {}

    const { query, generateReport } = await request.json();

    if (!query) {
      return NextResponse.json({ success: false, error: 'Query is required' }, { status: 400 });
    }

    if (!genAI) {
      // Helpful fallback when AI key/client is not available at runtime
      return NextResponse.json({
        success: true,
        rateLimited: true,
        data: {
          materialType: 'Mixed Plastics',
          weightKg: 1000,
          recycledPercent: 20,
          projectedSavingsKgCO2e: 800,
          notes: 'Fallback sample: GEMINI_API_KEY not configured in environment. Set key to enable AI calculations.'
        },
        message: 'AI service not configured. Showing sample calculation.'
      });
    }

  const apiKey = process.env.GEMINI_API_KEY;

  const candidateModels = ['gemini-1.5-flash-latest', 'gemini-1.0', 'text-bison-001'];
  let selectedModelInstance: any = null;
  let chosenModelName: string | null = null;

  const calculationPrompt = `
You are an expert in plastic waste management and environmental impact assessment. Analyze this business/project/event description and provide a comprehensive plastic footprint calculation.

Description: "${query}"

Please provide a detailed analysis in the following JSON format (respond ONLY with valid JSON, no additional text):

{
  "analysisType": "business|event|product|lifestyle",
  "industry": "detected_industry_type",
  "scale": "detected_scale_information",
  "region": "detected_or_assumed_region",
  "analysisNotes": "brief explanation of assumptions made",
  "plasticFootprint": {
    "totalAnnualPlastic": weight_in_kg_per_year,
    "breakdown": {
      "packaging": weight_in_kg,
      "singleUse": weight_in_kg,
      "equipment": weight_in_kg,
      "promotional": weight_in_kg,
      "other": weight_in_kg
    },
    "plasticTypes": [
      {
        "type": "plastic_type_name",
        "percentage": percentage_of_total,
        "recyclable": true_or_false,
        "biodegradable": true_or_false,
        "weight": weight_in_kg
      }
    ]
  },
  "environmentalImpact": {
    "carbonEquivalent": co2_emissions_from_plastic_production_kg,
    "oceanPollutionRisk": "high|medium|low",
    "landfillContribution": weight_in_kg,
    "recyclingPotential": percentage_recyclable,
    "biodegradationTime": "estimated_years_to_decompose"
  },
  "reductionOpportunities": [
    {
      "category": "reduction_category",
      "action": "specific_action",
      "potentialReduction": percentage_or_weight,
      "difficulty": "easy|medium|hard",
      "costImpact": "saves|neutral|costs",
      "timeframe": "immediate|short_term|long_term"
    }
  ],
  "alternatives": [
    {
      "currentItem": "plastic_item",
      "alternative": "sustainable_alternative",
      "reductionPercent": percentage_reduction,
      "costComparison": "cheaper|same|more_expensive",
      "availability": "widely_available|limited|emerging"
    }
  ],
  "confidence": decimal_between_0_and_1,
  "explanation": "comprehensive_analysis_and_recommendations_max_500_words",
  "recommendations": [
    "specific_actionable_recommendation_1",
    "specific_actionable_recommendation_2",
    "specific_actionable_recommendation_3"
  ]
}

IMPORTANT CALCULATION GUIDELINES:
- Consider all plastic touchpoints: packaging, products, operations, supply chain
- Include both direct and indirect plastic usage
- Account for regional waste management capabilities
- Consider plastic lifecycle: production  use  disposal
- Factor in contamination and recycling inefficiencies
- For events: consider attendee count, duration, catering, swag, setup
- For businesses: consider operations, products, packaging, offices
- Use realistic data based on industry standards and studies
- Include micro-plastics and secondary plastic impacts
- Consider seasonal variations and growth projections

Provide realistic calculations based on current plastic usage patterns and waste management data.
`;

    let calculation: any;
    try {
      let result: any = null;
      // Try candidate models
      for (const candidate of candidateModels) {
        try {
          selectedModelInstance = genAI.getGenerativeModel({ model: candidate });
          console.log('plastic-calculator: attempting model', candidate);
          result = await selectedModelInstance.generateContent(calculationPrompt);
          const upstreamStatus = result?.response?.status ?? result?.status;
          if (typeof upstreamStatus === 'number' && upstreamStatus >= 400) {
            console.warn('plastic-calculator: model', candidate, 'returned status', upstreamStatus);
            if (upstreamStatus === 404) continue;
            continue;
          }
          chosenModelName = candidate;
          console.log('plastic-calculator: model selected', chosenModelName);
          break;
        } catch (mErr) {
          console.warn('plastic-calculator: model', candidate, 'failed:', (mErr as any)?.message || mErr);
          result = null;
          continue;
        }
      }

      // If none of the candidates worked, try discovering models via ListModels
      if (!result) {
        try {
          const listUrl = `https://generativelanguage.googleapis.com/v1/models?key=${encodeURIComponent(apiKey || '')}`;
          const listResp = await fetch(listUrl);
          if (listResp.ok) {
            const listJson = await listResp.json();
            const remoteModels: string[] = (listJson?.models || [])
              .map((m: any) => String(m?.name || ''))
              .filter(Boolean)
              .map((n: string) => n.replace(/^models\//, ''));
            console.log('plastic-calculator: discovered models from ListModels:', remoteModels.join(', '));
            for (const remote of remoteModels) {
              if (candidateModels.includes(remote)) continue;
              try {
                selectedModelInstance = genAI.getGenerativeModel({ model: remote });
                console.log('plastic-calculator: attempting discovered model', remote);
                const r = await selectedModelInstance.generateContent(calculationPrompt);
                const upstreamStatus = r?.response?.status ?? r?.status;
                if (typeof upstreamStatus === 'number' && upstreamStatus >= 400) {
                  console.warn('plastic-calculator: discovered model', remote, 'returned status', upstreamStatus);
                  continue;
                }
                result = r;
                chosenModelName = remote;
                console.log('plastic-calculator: discovered model selected', chosenModelName);
                break;
              } catch (dmErr) {
                console.warn('plastic-calculator: discovered model', remote, 'failed:', (dmErr as any)?.message || dmErr);
                continue;
              }
            }
          } else {
            console.warn('plastic-calculator: ListModels request failed with status', listResp.status);
          }
        } catch (listErr) {
          console.warn('plastic-calculator: ListModels error:', (listErr as any)?.message || listErr);
        }
      }

      if (!result) {
        throw new Error('No candidate model produced a usable response');
      }

      const responseText = typeof result?.response?.text === 'function' ? await result.response.text() : String(result);

      // Clean the response to ensure it's valid JSON
      let cleanedResponse = responseText.trim();
      if (cleanedResponse.startsWith('```json')) {
        cleanedResponse = cleanedResponse.replace(/```json\n?/, '').replace(/\n?```$/, '');
      }
      if (cleanedResponse.startsWith('```')) {
        cleanedResponse = cleanedResponse.replace(/```\n?/, '').replace(/\n?```$/, '');
      }

      calculation = JSON.parse(cleanedResponse);
    } catch (parseError: any) {
      console.error('Plastic AI response parsing/error:', parseError?.status || parseError?.message || parseError);

      return NextResponse.json({
        success: true,
        rateLimited: true,
        data: calculateDeterministicPlastic(query),
        message: 'AI interpretation unavailable. Enter structured inputs.'
      });
    }

    // Validate required fields
    if (!calculation?.plasticFootprint?.totalAnnualPlastic) {
      return NextResponse.json({ success: false, error: 'AI calculation incomplete. Please provide more details.' }, { status: 400 });
    }

    // Optional report generation
    let reportContent: string | null = null;
    if (generateReport) {
      const reportPrompt = `
Generate a comprehensive plastic footprint assessment report based on this calculation data:

${JSON.stringify(calculation, null, 2)}

Original Query: "${query}"

Create a professional PDF-style report in HTML format with:
1. Executive Summary
2. Plastic Footprint Analysis
3. Environmental Impact Assessment
4. Reduction Strategies & Alternatives
5. Implementation Timeline
6. Cost-Benefit Analysis
7. Monitoring & Tracking Plan

Format as complete HTML document with inline CSS for professional styling suitable for PDF generation.
Include charts/tables using HTML/CSS, professional formatting, and actionable insights.
Focus on practical steps and measurable outcomes.
`;

      try {
        if (!selectedModelInstance && chosenModelName) {
          selectedModelInstance = genAI.getGenerativeModel({ model: chosenModelName });
        }
        if (selectedModelInstance) {
          const reportResult = await selectedModelInstance.generateContent(reportPrompt);
          reportContent = typeof reportResult?.response?.text === 'function' ? await reportResult.response.text() : String(reportResult);
        }
      } catch (reportError) {
        console.error('Report generation error:', (reportError as any)?.message || reportError);
        // Continue without report if generation fails
      }
    }

    return NextResponse.json({
      success: true,
      data: {
        ...calculation,
        query,
        timestamp: new Date().toISOString(),
        reportContent
      }
    });
  } catch (error) {
    console.error('Plastic Calculator error:', (error as any)?.status || (error as any)?.message || error);
    return NextResponse.json({ success: false, error: 'Internal server error' }, { status: 500 });
  }
}
