# With RAG vs without RAG

Model: Qwen2.5-1.5B-Instruct (Q4_K_M, llama.cpp). The scripts default to `qwen2.5:7b` through Ollama (`OLLAMA_MODEL`); this run used a smaller quantised model on CPU because the sandbox has no Ollama.

## How does an MCP client tell the server which protocol version it is speaking now?

**Without RAG**

> The MCP (Multi-Protocol Client) client tells the server which protocol version it is speaking by sending a message that includes the version number. This is typically done through a protocol known as the "version negotiation" or "protocol versioning" mechanism.
> When the MCP client connects to the server, it sends a message that includes the version number of the protocol it is using. The server then checks the version number and determines whether it is compatible with the version of the protocol that the client is using.
> If the server is not compatible with the version of the protocol that the client is using, it will reject the connection and inform the client that the protocol version is not supported. If the server is compatible with the version of the protocol that the client is using, the connection will be established and the client and server will continue to communicate using that protocol version.
> This version negotiation mechanism allows multiple versions of a protocol to coexist on the same network, and allows clients to switch between different versions of the protocol as needed.

**With RAG**

> An MCP client tells the server which protocol version it is speaking now by declaring the protocol version in its `_meta` field on every request. This is part of the protocol version negotiation process described in the context excerpts.

Top source: `basic/versioning.mdx` (chunk 0, score 1.00)


## What happened to the initialize request and the notifications/initialized notification?

**Without RAG**

> The `initialize` request and the `initialized` notification are part of the WebRTC (Web Real-Time Communication) API. They are used to indicate that a WebRTC connection has been successfully established and is ready to use.
> The `initialize` request is sent by the client (e.g., a browser) to the server (e.g., a peer-to-peer connection) to request the connection to be established. The server responds with the `initialized` notification, which indicates that the connection has been successfully established and is ready to use.
> The `initialize` request and the `initialized` notification are used to establish a WebRTC connection between two peers. Once the connection is established, the peers can start exchanging data and media streams.
> It's important to note that the `initialize` request and the `initialized` notification are part of the WebRTC API and are not part of the HTML5 specification. They are defined in the WebRTC specification and are used by the WebRTC implementation to establish a connection between two peers.

**With RAG**

> The Model Context Protocol (MCP) specification has removed the protocol-level sessions and the `Mcp-Session-Id` header from the Streamable HTTP transport. The endpoints `tools/list`, `resources/list`, and `prompts/list` no longer vary per-connection. Servers that need cross-call state use explicit, server-minted handles passed as ordinary tool arguments.

Top source: `basic/patterns/subscriptions.mdx` (chunk 0, score 0.93)

## What is MRTR in MCP and what does resultType have to do with it?

**Without RAG**

> MRTR is an acronym for "Minimum Required Time" in the context of MCP (Multi-Channel Processing). It refers to the minimum amount of time that a channel must be available to process data. This is important because it ensures that the system can handle multiple channels without overloading any single channel.
> 
> The "resultType" in MCP refers to the type of result that the system is expected to return. There are several possible result types, including:
> 
> 1. "None" - This means that no result is expected to be returned.
> 2. "Single" - This means that only one result is expected to be returned.
> 3. "Multiple" - This means that multiple results are expected to be returned.
> 4. "Error" - This means that an error is expected to be returned.
> 5. "Warning" - This means that a warning is expected to be returned.
> 
> The resultType is important because it helps the system to know how to interpret the results it receives. For example, if the system is expecting a single result, it should only return that result. If it is expecting multiple results, it should return all of them. If it is expecting an error, it should return an error message. If it is expecting a warning,

**With RAG**

> MRTR stands for Multi Round-Trip Requests, which was introduced in this version of the MCP specification. It replaces the previous approach of sending server-initiated requests. Servers **MUST** send server-to-client requests (such as `roots/list`, `sampling/createMessage`, or `elicitation/create`) using the MRTR pattern. The previous pattern of server-initiated requests is no longer supported. This is a breaking change.
> 
> The `resultType` field in a result indicates the type of the result being returned. MCP supports polymorphic result types, allowing servers to return different structures based on the outcome of the request. The `resultType` field is a string that clients can use to determine how to parse and handle the `result` object.

Top source: `basic/index.mdx` (chunk 1, score 0.92)

## What does the server/discover request do and who has to implement it?

**Without RAG**

> The "server/discover" request is a protocol used in the Internet Protocol (IP) suite, specifically in the Internet Control Message Protocol (ICMP) subprotocol. This request is used by a host to discover the IP address of a server that is known to be reachable. The server/discover request is part of the ICMP protocol, which is used for error reporting and other control messages.
> 
> The server/discover request is implemented by the client (the host that is trying to discover the IP address of a server) and the server (the server that is known to be reachable). The client sends the server/discover request to the server, and the server responds with an ICMP echo reply message. The client then uses the IP address in the echo reply message to establish a connection with the server.
> 
> In summary, the server/discover request is a protocol used by a client to discover the IP address of a server, and it is implemented by both the client and the server.

**With RAG**

> The server/discover request lets a client query a server's supported protocol versions, capabilities, and identity before sending any other requests. Servers **MUST** implement it.

Top source: `server/discover.mdx` (chunk 0, score 0.85)

## What replaced the HTTP GET endpoint for server-to-client notifications?

**Without RAG**

> The HTTP POST endpoint was introduced as an alternative to the HTTP GET endpoint for server-to-client notifications.

**With RAG**

> The HTTP GET endpoint for server-to-client notifications was removed in the Streamable HTTP transport introduced in protocol version 2026-07-28.

Top source: `basic/patterns/subscriptions.mdx` (chunk 0, score 1.00)

## What replaced ping and logging/setLevel?

**Without RAG**

> In the context of log management and monitoring, the terms "ping" and "logging/setLevel" have been replaced by "metrics" and "metrics aggregation". These terms are used to describe the process of collecting and analyzing data to provide insights into the performance and behavior of systems and applications.
> "Metrics" refer to specific pieces of data that are collected about a system or application, such as CPU usage, memory usage, network latency, and response time. These metrics are typically collected in real-time or near real-time and are used to monitor the performance and behavior of the system.
> "Metrics aggregation" refers to the process of combining and analyzing multiple metrics to provide a more comprehensive view of the system's performance and behavior. This can involve calculating metrics such as average response time, maximum response time, and standard deviation, among others.
> In the context of log management and monitoring, "metrics" and "metrics aggregation" have replaced "ping" and "logging/setLevel" as the primary means of collecting and analyzing data about systems and applications.

**With RAG**

> The `ping` and `logging/setLevel` features were replaced by the `server/discover` RPC.

Top source: `changelog.mdx` (chunk 0, score 0.88)
