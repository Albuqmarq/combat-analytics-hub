import { NextResponse } from 'next/server';
import { GATEWAY_URL } from '@/lib/gateway';


export async function GET(request: Request) {
  try {
    const { searchParams } = new URL(request.url);
    const qs = searchParams.toString();
    const response = await fetch(`${GATEWAY_URL}/api/v1/fighters?${qs}`);
    const data = await response.json();
    return NextResponse.json(data, { status: response.status });
  } catch (error) {
    console.error('BFF fighters list error:', error);
    return NextResponse.json({ error: 'Erro interno no BFF' }, { status: 500 });
  }
}
