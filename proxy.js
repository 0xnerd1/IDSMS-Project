/**
 * Minimal HTTP reverse proxy.
 * Listens on PORT (default 5000) and forwards every request to Flask on FLASK_PORT (default 5001).
 * Used so the Replit artifact workflow detects the port quickly (Node opens it in <100 ms)
 * while the actual Flask app serves all content.
 */
const http = require("http");

const LISTEN_PORT = parseInt(process.env.PORT || "5000", 10);
const FLASK_PORT = parseInt(process.env.FLASK_PORT || "5001", 10);

const server = http.createServer((clientReq, clientRes) => {
  const options = {
    hostname: "127.0.0.1",
    port: FLASK_PORT,
    path: clientReq.url,
    method: clientReq.method,
    headers: {
      ...clientReq.headers,
      host: `127.0.0.1:${FLASK_PORT}`,
    },
  };

  const proxyReq = http.request(options, (proxyRes) => {
    clientRes.writeHead(proxyRes.statusCode, proxyRes.headers);
    proxyRes.pipe(clientRes, { end: true });
  });

  proxyReq.on("error", (err) => {
    clientRes.writeHead(502, { "Content-Type": "text/plain" });
    clientRes.end(`Bad Gateway: Flask not ready yet. ${err.message}`);
  });

  clientReq.pipe(proxyReq, { end: true });
});

server.listen(LISTEN_PORT, "0.0.0.0", () => {
  console.log(`Proxy listening on port ${LISTEN_PORT} → Flask on port ${FLASK_PORT}`);
});
