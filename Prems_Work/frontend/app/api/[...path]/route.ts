// Forwards browser requests to the local FastAPI service. The internal callback is not reachable from here.
export const dynamic = "force-dynamic";

async function forward(request: Request, { params }: { params: Promise<{ path: string[] }> }) {
  const { path } = await params;
  if (path[0] !== "runs") return Response.json({ detail: "Not found." }, { status: 404 });
  const origin = request.headers.get("origin");
  if (origin && new URL(origin).host !== request.headers.get("host"))
    return Response.json({ detail: "Cross-site requests are not allowed." }, { status: 403 });
  const url = `http://127.0.0.1:${process.env.BACKEND_PORT || "8000"}/api/${path.map(encodeURIComponent).join("/")}${new URL(request.url).search}`;
  const type = request.headers.get("content-type");
  try {
    const reply = await fetch(url, {
      method: request.method,
      headers: type ? { "content-type": type } : {},
      body: request.method === "POST" ? await request.arrayBuffer() : undefined,
      cache: "no-store",
    });
    const headers = new Headers({ "cache-control": "no-store" });
    for (const name of ["content-type", "content-disposition"]) {
      const value = reply.headers.get(name);
      if (value) headers.set(name, value);
    }
    return new Response(reply.body, { status: reply.status, headers });
  } catch {
    return Response.json({ detail: "The backend is not running. Start the app again with the run command." }, { status: 502 });
  }
}

export { forward as GET, forward as POST };
