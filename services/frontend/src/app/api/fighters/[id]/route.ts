import { NextResponse } from 'next/server';
import { GATEWAY_URL } from '@/lib/gateway';


export async function GET(
  _request: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  try {
    const { id } = await params;
    const response = await fetch(`${GATEWAY_URL}/api/v1/fighters/${encodeURIComponent(id)}`);
    const data = await response.json();
    return NextResponse.json(data, { status: response.status });
  } catch (error) {
    console.error('BFF fighter detail error:', error);
    return NextResponse.json({ error: 'Erro interno no BFF' }, { status: 500 });
  }
}
