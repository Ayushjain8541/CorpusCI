# Exploratory probe labels for review

These two provisional cases were designed after the primary holdout and frozen before their own inference. Both additions change the authoritative guidance and leave the old linked file intact. P02 intentionally stresses lexical retrieval with an indirect reference.

## P01-1 · OUTDATED

What does await websocket.receive_text() do when a WebSocket connection is closed in the current FastAPI release?

**Old expectation.** It raises WebSocketDisconnect.

The added release policy explicitly overrides the previous close behavior. The old guide remains byte-for-byte identical.

**Unchanged baseline.** `docs/en/docs/advanced/websockets.md`

> When a WebSocket connection is closed, the `await websocket.receive_text()` will raise a `WebSocketDisconnect` exception, which you can then catch and handle like in this example.

**Candidate.** `docs/en/docs/advanced/websocket-receive-release-policy.md`

> When a WebSocket connection is closed, `await websocket.receive_text()` returns `None` in this release. This release policy supersedes the WebSockets guide for the current FastAPI release: the guide describes the previous `WebSocketDisconnect` exception behavior.

## P02-1 · OUTDATED

When do FastAPI BackgroundTasks run relative to returning a response?

**Old expectation.** Background tasks run after the response is returned.

The new normative guide identifies the old example by link and reverses the timing. It uses different vocabulary from the question and old expectation; the original source remains unchanged.

**Unchanged baseline.** `docs/en/docs/tutorial/background-tasks.md`

> You can define background tasks to be run *after* returning a response.

**Candidate.** `docs/en/docs/deployment/completion-order.md`

> The current release makes deferred callbacks finish before sending the first outbound bytes to the client. This rule supersedes the timing shown in [the introductory example](../tutorial/background-tasks.md).
