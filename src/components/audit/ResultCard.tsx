interface ResultCardProps { result: unknown; prevImage: File | null; currImage: File | null; }
export function ResultCard({ result }: ResultCardProps) {
 return <section><h2>Submitted evidence analysis</h2><p>Automated analysis is pre-verification evidence only.</p><pre className="whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre></section>;
}
