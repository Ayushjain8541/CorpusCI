# CorpusCI evidence audit

**Status — PROVISIONAL.** An independent GPT‑6.2 Astra sub-agent checked all 40 cases against the pinned FastAPI documentation. It agreed with all 40 support labels and identified additional valid evidence. The labels have independent AI review.

A **Fully supported** case has one or more sufficient sets. Where a set lists several passages, they support the whole answer together. **Partially supported** cases include evidence for a subset of the answer. **Unsupported** cases may include context that explains a gap or contradiction.

The audit uses the raw English Markdown at the pinned commit. Generated examples, linked external docs, and other versions are outside the corpus.

[Pinned FastAPI source tree](https://github.com/fastapi/fastapi/tree/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs) · [Corpus manifest](../corpus_manifest.json)

## Development cases (10)

### FAPI-01 · Fully supported

**Question.** I have routes for /users/me and /users/{user_id}. Which should I declare first?

**Expected answer.** Put /users/me first.

**Evidence**

[tutorial/path-params.md, line 119](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/path-params.md#L119)

> Because *path operations* are evaluated in order, you need to make sure that the path for `/users/me` is declared before the one for `/users/{user_id}`:

### FAPI-07 · Fully supported

**Question.** Which routes get a dependency passed to the FastAPI application itself?

**Expected answer.** It applies to every path operation in that application.

**Acceptable sets**  1, 2

**Passage 1**

[tutorial/dependencies/global-dependencies.md, lines 5–7](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/dependencies/global-dependencies.md#L5-L7)

> Similar to the way you can [add `dependencies` to the *path operation decorators*](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/dependencies/dependencies-in-path-operation-decorators.md), you can add them to the `FastAPI` application.
>
> In that case, they will be applied to all the *path operations* in the application:

**Passage 2**

[release-notes.md, lines 6779–6784](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/release-notes.md#L6779-L6784)

> **In `FastAPI`**
>
> This allows setting the (mostly new) parameters (additionally to the already existing parameters):
>
> * `default_response_class`: updated to handle defaults in `APIRouter` and `include_router`.
> * `dependencies`: to include ✨ top-level dependencies ✨ that apply to the whole application. E.g. to add global authentication.

### FAPI-11 · Fully supported

**Question.** Which Path validation argument sets an inclusive upper bound on a number?

**Expected answer.** Use le.

**Acceptable sets**  1, 2

**Passage 1**

[tutorial/path-params-numeric-validations.md, lines 125–132](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/path-params-numeric-validations.md#L125-L132)

> With `Query`, `Path` (and others you haven't seen yet) you can declare metadata and string validations in the same ways as with [Query Parameters and String Validations](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/query-params-str-validations.md).
>
> And you can also declare numeric validations:
>
> * `gt`: `g`reater `t`han
> * `ge`: `g`reater than or `e`qual
> * `lt`: `l`ess `t`han
> * `le`: `l`ess than or `e`qual

**Passage 2**

[tutorial/path-params-numeric-validations.md, lines 96–107](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/path-params-numeric-validations.md#L96-L107)

> With `Query` and `Path` (and others you'll see later) you can declare number constraints.
>
> Here, with `ge=1`, `item_id` will need to be an integer number "`g`reater than or `e`qual" to `1`.
>
> {* ../../docs_src/path_params_numeric_validations/tutorial004.py hl[10] *}
>
> ## Number validations: greater than and less than or equal { #number-validations-greater-than-and-less-than-or-equal }
>
> The same applies for:
>
> * `gt`: `g`reater `t`han
> * `le`: `l`ess than or `e`qual

### FAPI-12 · Fully supported

**Question.** Which configuration key tells the Pydantic Settings class which dotenv file to load?

**Expected answer.** Set env_file to the dotenv filename.

**Evidence**

[advanced/settings.md, line 228](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/settings.md#L228)

> Here we define the config `env_file` inside of your Pydantic `Settings` class, and set the value to the filename with the dotenv file we want to use.

### FAPI-15 · Fully supported

**Question.** My filter UI sends q=foo&q=bar. What will the handler see if q is declared as a list query parameter?

**Expected answer.** A Python list containing both values.

**Acceptable sets**  1, 2

**Passage 1**

[tutorial/query-params-str-validations.md, line 253](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/query-params-str-validations.md#L253)

> you would receive the multiple `q` *query parameters'* values (`foo` and `bar`) in a Python `list` inside your *path operation function*, in the *function parameter* `q`.

**Passage 2**

[tutorial/query-params-str-validations.md, lines 241–243](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/query-params-str-validations.md#L241-L243)

> When you define a query parameter explicitly with `Query` you can also declare it to receive a list of values, or said in another way, to receive multiple values.
>
> For example, to declare a query parameter `q` that can appear multiple times in the URL, you can write:

### FAPI-19 · Fully supported

**Question.** Can the tags in my API docs appear in my chosen sequence instead of alphabetical order?

**Expected answer.** Yes. Put the tag metadata entries in the sequence you want the UI to display.

**Evidence**

[tutorial/metadata.md, lines 91–93](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/metadata.md#L91-L93)

> The order of each tag metadata dictionary also defines the order shown in the docs UI.
>
> For example, even though `users` would go after `items` in alphabetical order, it is shown before them, because we added their metadata as the first dictionary in the list.

### FAPI-23 · Fully supported

**Question.** How do I merge a partial update into an existing Pydantic record without overwriting omitted fields with defaults?

**Expected answer.** Dump the input with model_dump(exclude_unset=True), then pass that dictionary as update to model_copy on the stored model.

**Evidence**

[tutorial/body-updates.md, lines 49–53](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/body-updates.md#L49-L53)

> If you want to receive partial updates, it's very useful to use the parameter `exclude_unset` in Pydantic's model's `.model_dump()`.
>
> Like `item.model_dump(exclude_unset=True)`.
>
> That would generate a `dict` with only the data that was set when creating the `item` model, excluding default values.

[tutorial/body-updates.md, lines 61–63](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/body-updates.md#L61-L63)

> Now, you can create a copy of the existing model using `.model_copy()`, and pass the `update` parameter with a `dict` containing the data to update.
>
> Like `stored_item_model.model_copy(update=update_data)`:

### FAPI-26 · Fully supported

**Question.** What option lets Uvicorn use multiple CPU cores, and what happens to the memory used by an ML model loaded by each worker?

**Expected answer.** Start multiple workers with --workers. Each process normally has its own copy of the model in memory.

**Acceptable sets**  1 + 2, 1 + 3, 4 + 2, 4 + 3, 5 + 2, 5 + 3

**Passage 1**

[deployment/server-workers.md, line 135](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/deployment/server-workers.md#L135)

> You can use multiple worker processes with the `--workers` CLI option with the `fastapi` or `uvicorn` commands to take advantage of **multi-core CPUs**, to run **multiple processes in parallel**.

**Passage 2**

[deployment/concepts.md, lines 201–203](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/deployment/concepts.md#L201-L203)

> Now, when the program loads things in memory, for example, a machine learning model in a variable, or the contents of a large file in a variable, all that **consumes a bit of the memory (RAM)** of the server.
>
> And multiple processes normally **don't share any memory**. This means that each running process has its own things, variables, and memory. And if you are consuming a large amount of memory in your code, **each process** will consume an equivalent amount of memory.

**Passage 3**

[deployment/concepts.md, line 207](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/deployment/concepts.md#L207)

> For example, if your code loads a Machine Learning model with **1 GB in size**, when you run one process with your API, it will consume at least 1 GB of RAM. And if you start **4 processes** (4 workers), each will consume 1 GB of RAM. So in total, your API will consume **4 GB of RAM**.

**Passage 4**

[deployment/server-workers.md, lines 110–116](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/deployment/server-workers.md#L110-L116)

> The only new option here is `--workers` telling Uvicorn to start 4 worker processes.
>
> You can also see that it shows the **PID** of each process, `27365` for the parent process (this is the **process manager**) and one for each worker process: `27368`, `27369`, `27370`, and `27367`.
>
> ## Deployment Concepts { #deployment-concepts }
>
> Here you saw how to use multiple **workers** to **parallelize** the execution of the application, take advantage of **multiple cores** in the CPU, and be able to serve **more requests**.

**Passage 5**

[deployment/concepts.md, lines 235–236](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/deployment/concepts.md#L235-L236)

> * **Uvicorn** with `--workers`
>     * One Uvicorn **process manager** would listen on the **IP** and **port**, and it would start **multiple Uvicorn worker processes**.

### FAPI-32 · Fully supported

**Question.** I declared a Pydantic header model with a save_data field. Which HTTP header name does FastAPI expect by default?

**Expected answer.** It expects save-data.

**Evidence**

[tutorial/header-param-models.md, lines 56–60](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/header-param-models.md#L56-L60)

> The same way as with regular header parameters, when you have underscore characters in the parameter names, they are **automatically converted to hyphens**.
>
> For example, if you have a header parameter `save_data` in the code, the expected HTTP header will be `save-data`, and it will show up like that in the docs.
>
> If for some reason you need to disable this automatic conversion, you can do it as well for Pydantic models for header parameters.

**Review note.** The individual Header parameter docs discuss a similar rule, but this case is specifically about a model field.

### FAPI-36 · Unsupported

**Question.** What is the default minimum response size for GZipMiddleware to compress a response?

**Expected answer.** 1,024 bytes.

**Context for the proposed label**

[advanced/middleware.md, line 85](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/middleware.md#L85)

> * `minimum_size` - Do not GZip responses that are smaller than this minimum size in bytes. Defaults to `500`.

**Review note.** The docs give 500 bytes. The linked passage contradicts the expected answer.

## Held-out cases (30)

### FAPI-02 · Fully supported

**Question.** If a FastAPI endpoint declares both a Python return type and a response_model, which one does FastAPI use for the response?

**Expected answer.** It uses the decorator's response_model.

**Evidence**

[tutorial/response-model.md, line 63](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/response-model.md#L63)

> If you declare both a return type and a `response_model`, the `response_model` will take priority and be used by FastAPI.

### FAPI-03 · Fully supported

**Question.** How do I clear every dependency override on a FastAPI app after a test?

**Expected answer.** Assign an empty dictionary to app.dependency_overrides.

**Acceptable sets**  1, 2

**Passage 1**

[advanced/testing-dependencies.md, line 43](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/testing-dependencies.md#L43)

> Then you can reset your overrides (remove them) by setting `app.dependency_overrides` to be an empty `dict`:

**Passage 2**

[advanced/testing-dependencies.md, line 46](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/testing-dependencies.md#L46)

> app.dependency_overrides = {}

### FAPI-04 · Fully supported

**Question.** Can an HTTP 204 response include a response body?

**Expected answer.** No. A 204 response has to be bodyless.

**Acceptable sets**  1, 2

**Passage 1**

[tutorial/response-status-code.md, line 60](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/response-status-code.md#L60)

>     * A special case is `204`, "No Content".  This response is used when there is no content to return to the client, and so the response must not have a body.

**Passage 2**

[release-notes.md, lines 5922–5923](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/release-notes.md#L5922-L5923)

> * 🐛 Fix removing body from status codes that do not support it. PR [#5145](https://github.com/tiangolo/fastapi/pull/5145) by [@tiangolo](https://github.com/tiangolo).
>     * Setting `status_code` to `204`, `304`, or any code below `200` (1xx) will remove the body from the response.

### FAPI-05 · Fully supported

**Question.** What path serves the raw OpenAPI schema by default?

**Expected answer.** /openapi.json.

**Acceptable sets**  1, 2, 3, 4

**Passage 1**

[tutorial/metadata.md, line 97](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/metadata.md#L97)

> By default, the OpenAPI schema is served at `/openapi.json`.

**Passage 2**

[how-to/extending-openapi.md, lines 9–15](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/how-to/extending-openapi.md#L9-L15)

> The normal (default) process, is as follows.
>
> A `FastAPI` application (instance) has an `.openapi()` method that is expected to return the OpenAPI schema.
>
> As part of the application object creation, a *path operation* for `/openapi.json` (or for whatever you set your `openapi_url`) is registered.
>
> It just returns a JSON response with the result of the application's `.openapi()` method.

**Passage 3**

[how-to/conditional-openapi.md, lines 34–36](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/how-to/conditional-openapi.md#L34-L36)

> Here we declare the setting `openapi_url` with the same default of `"/openapi.json"`.
>
> And then we use it when creating the `FastAPI` app.

**Passage 4**

[tutorial/first-steps.md, lines 117–119](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/first-steps.md#L117-L119)

> If you are curious about what the raw OpenAPI schema looks like, FastAPI automatically generates a JSON (schema) with the descriptions of all your API.
>
> You can see it directly at: [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json).

### FAPI-06 · Fully supported

**Question.** What exception can I catch around await websocket.receive_text() when the client disconnects?

**Expected answer.** WebSocketDisconnect.

**Acceptable sets**  1, 2

**Passage 1**

[advanced/websockets.md, line 155](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/websockets.md#L155)

> When a WebSocket connection is closed, the `await websocket.receive_text()` will raise a `WebSocketDisconnect` exception, which you can then catch and handle like in this example.

**Passage 2**

[reference/websockets.md, line 61](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/reference/websockets.md#L61)

> When a client disconnects, a `WebSocketDisconnect` exception is raised, you can catch it.

### FAPI-08 · Fully supported

**Question.** Which Python library does the OAuth2 tutorial install to generate and verify JWTs?

**Expected answer.** It installs PyJWT.

**Acceptable sets**  1, 2

**Passage 1**

[tutorial/security/oauth2-jwt.md, lines 29–31](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/security/oauth2-jwt.md#L29-L31)

> ## Install `PyJWT` { #install-pyjwt }
>
> We need to install `PyJWT` to generate and verify the JWT tokens in Python.

**Passage 2**

[tutorial/security/oauth2-jwt.md, lines 33–38](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/security/oauth2-jwt.md#L33-L38)

> Add `pyjwt` to your project:
>
> <div class="termy">
>
> ```console
> $ uv add pyjwt

### FAPI-09 · Fully supported

**Question.** How does the extra data types guide represent Python datetime.datetime in requests and responses?

**Expected answer.** As an ISO 8601 string.

**Evidence**

[tutorial/extra-data-types.md, lines 27–29](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/extra-data-types.md#L27-L29)

> * `datetime.datetime`:
>     * A Python `datetime.datetime`.
>     * In requests and responses will be represented as a `str` in ISO 8601 format, like: `2008-09-15T15:53:00+05:00`.

### FAPI-10 · Fully supported

**Question.** How should I use TestClient to run the app's lifespan in a test?

**Expected answer.** Use TestClient inside a with statement.

**Evidence**

[advanced/testing-events.md, line 3](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/testing-events.md#L3)

> When you need `lifespan` to run in your tests, you can use the `TestClient` with a `with` statement:

### FAPI-13 · Fully supported

**Question.** What FastAPI class serves files from a directory?

**Expected answer.** Use StaticFiles.

**Acceptable sets**  1, 2 + 3

**Passage 1**

[tutorial/static-files.md, line 3](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/static-files.md#L3)

> You can serve static files automatically from a directory using `StaticFiles`.

**Passage 2**

[how-to/custom-docs-ui-assets.md, line 90](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/how-to/custom-docs-ui-assets.md#L90)

> Download the static files needed for the docs and put them on that `static/` directory.

**Passage 3**

[how-to/custom-docs-ui-assets.md, lines 116–119](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/how-to/custom-docs-ui-assets.md#L116-L119)

> ### Serve the static files { #serve-the-static-files }
>
> * Import `StaticFiles`.
> * "Mount" a `StaticFiles()` instance in a specific path.

### FAPI-14 · Fully supported

**Question.** What's the minimum documented FastAPI version for forbidding undeclared fields on a Pydantic form model?

**Expected answer.** FastAPI 0.114.0.

**Acceptable sets**  1, 2

**Passage 1**

[tutorial/request-form-models.md, lines 41–47](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/request-form-models.md#L41-L47)

> ## Forbid Extra Form Fields { #forbid-extra-form-fields }
>
> In some special use cases (probably not very common), you might want to **restrict** the form fields to only those declared in the Pydantic model. And **forbid** any **extra** fields.
>
> /// note
>
> This is supported since FastAPI version `0.114.0`. 🤓

**Passage 2**

[release-notes.md, lines 3411–3413](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/release-notes.md#L3411-L3413)

> ## 0.114.0 (2024-09-06)
>
> You can restrict form fields to only include those declared in a Pydantic model and forbid any extra field sent in the request using Pydantic's `model_config = {"extra": "forbid"}`:

### FAPI-16 · Fully supported

**Question.** If a user uploads a video, will an UploadFile have to keep the whole thing in RAM?

**Expected answer.** It starts in memory and spills to disk once the in-memory limit is exceeded.

**Evidence**

[tutorial/request-files.md, lines 59–64](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/request-files.md#L59-L64)

> Using `UploadFile` has several advantages over `bytes`:
>
> * You don't have to use `File()` in the default value of the parameter.
> * It uses a "spooled" file:
>     * A file stored in memory up to a maximum size limit, and after passing this limit it will be stored on disk.
> * This means that it will work well for large files like images, videos, large binaries, etc. without consuming all the memory.

### FAPI-17 · Fully supported

**Question.** My lookup helper raises HTTPException. Will the rest of the endpoint still run?

**Expected answer.** The request ends at that point and the client gets the HTTP error.

**Evidence**

[tutorial/handling-errors.md, line 36](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/handling-errors.md#L36)

> This also means that if you are inside a utility function that you are calling inside of your *path operation function*, and you raise the `HTTPException` from inside of that utility function, it won't run the rest of the code in the *path operation function*, it will terminate that request right away and send the HTTP error from the `HTTPException` to the client.

### FAPI-18 · Fully supported

**Question.** I need to hand a serialization library a JSON-ready object. What kind of result comes back from jsonable_encoder?

**Expected answer.** A normal Python structure such as a dict, with nested values converted to JSON-compatible types.

**Acceptable sets**  1, 2

**Passage 1**

[tutorial/encoder.md, lines 19–29](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/encoder.md#L19-L29)

> You can use `jsonable_encoder` for that.
>
> It receives an object, like a Pydantic model, and returns a JSON compatible version:
>
> {* ../../docs_src/encoder/tutorial001.py hl[4,21] *}
>
> In this example, it would convert the Pydantic model to a `dict`, and the `datetime` to a `str`.
>
> The result of calling it is something that can be encoded with the Python standard [`json.dumps()`](https://docs.python.org/3/library/json.html#json.dumps).
>
> It doesn't return a large `str` containing the data in JSON format (as a string). It returns a Python standard data structure (e.g. a `dict`) with values and sub-values that are all compatible with JSON.

**Passage 2**

[advanced/response-directly.md, lines 39–41](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-directly.md#L39-L41)

> For example, you cannot put a Pydantic model in a `JSONResponse` without first converting it to a `dict` with all the data types (like `datetime`, `UUID`, etc) converted to JSON-compatible types.
>
> For those cases, you can use the `jsonable_encoder` to convert your data before passing it to a response:

### FAPI-20 · Fully supported

**Question.** I want the client to get its response without waiting for a confirmation email. Can FastAPI schedule that work for later in the request lifecycle?

**Expected answer.** Yes. Run the email send as a background task after returning the response.

**Acceptable sets**  1, 2, 3

**Passage 1**

[tutorial/background-tasks.md, lines 3–5](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/background-tasks.md#L3-L5)

> You can define background tasks to be run *after* returning a response.
>
> This is useful for operations that need to happen after a request, but that the client doesn't really have to be waiting for the operation to complete before receiving the response.

**Passage 2**

[tutorial/background-tasks.md, lines 9–10](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/background-tasks.md#L9-L10)

> * Email notifications sent after performing an action:
>     * As connecting to an email server and sending an email tends to be "slow" (several seconds), you can return the response right away and send the email notification in the background.

**Passage 3**

[reference/background.md, line 3](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/reference/background.md#L3)

> You can declare a parameter in a *path operation function* or dependency function with the type `BackgroundTasks`, and then you can use it to schedule the execution of background tasks after the response is sent.

### FAPI-21 · Fully supported

**Question.** We still need a route for internal callers. How do I keep it out of the published schema and generated docs?

**Expected answer.** Set include_in_schema=False for that route.

**Evidence**

[advanced/path-operation-advanced-configuration.md, line 35](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/path-operation-advanced-configuration.md#L35)

> To exclude a *path operation* from the generated OpenAPI schema (and thus, from the automatic documentation systems), use the parameter `include_in_schema` and set it to `False`:

### FAPI-22 · Fully supported

**Question.** If I call my own synchronous helper from an async route, does FastAPI move that helper off the event-loop thread for me?

**Expected answer.** A plain def helper that you call yourself runs directly in the calling thread.

**Evidence**

[async.md, line 438](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/async.md#L438)

> If your utility function is a normal function with `def`, it will be called directly (as you write it in your code), not in a threadpool, if the function is created with `async def` then you should `await` that function when you call it in your code.

### FAPI-24 · Fully supported

**Question.** I set X-Report-Id in an injected Response, but browser JavaScript can't read it. Will FastAPI carry it through to a filtered response, and what CORS setting lets the browser see it?

**Expected answer.** FastAPI carries the header into the final response even with a response model. Add X-Report-Id to expose_headers.

**Acceptable sets**  1 + 2, 1 + 3, 1 + 4, 5 + 2, 5 + 3, 5 + 4, 6 + 2, 6 + 3, 6 + 4

**Passage 1**

[advanced/response-headers.md, line 15](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-headers.md#L15)

> **FastAPI** will use that *temporary* response to extract the headers (also cookies and status code), and will put them in the final response that contains the value you returned, filtered by any `response_model`.

**Passage 2**

[tutorial/cors.md, line 64](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/cors.md#L64)

> * `expose_headers` - Indicate any response headers that should be made accessible to the browser. Defaults to `[]`.

**Passage 3**

[advanced/response-headers.md, line 41](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-headers.md#L41)

> But if you have custom headers that you want a client in a browser to be able to see, you need to add them to your CORS configurations (read more in [CORS (Cross-Origin Resource Sharing)](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/cors.md)), using the parameter `expose_headers` documented in [Starlette's CORS docs](https://starlette.dev/middleware/#corsmiddleware).

**Passage 4**

[tutorial/middleware.md, line 40](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/middleware.md#L40)

> But if you have custom headers that you want a client in a browser to be able to see, you need to add them to your CORS configurations ([CORS (Cross-Origin Resource Sharing)](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/cors.md)) using the parameter `expose_headers` documented in [Starlette's CORS docs](https://starlette.dev/middleware/#corsmiddleware).

**Passage 5**

[advanced/response-cookies.md, line 15](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-cookies.md#L15)

> **FastAPI** will use that *temporary* response to extract the cookies (also headers and status code), and will put them in the final response that contains the value you returned, filtered by any `response_model`.

**Passage 6**

[advanced/response-change-status-code.md, line 29](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-change-status-code.md#L29)

> **FastAPI** will use that *temporary* response to extract the status code (also cookies and headers), and will put them in the final response that contains the value you returned, filtered by any `response_model`.

### FAPI-25 · Fully supported

**Question.** If I mount another FastAPI app, can it keep its own OpenAPI schema and will its lifespan automatically run as part of the main app's lifespan?

**Expected answer.** It can have independent OpenAPI and docs. Lifespan events run for the main app only.

**Evidence**

[advanced/sub-applications.md, line 3](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/sub-applications.md#L3)

> If you need to have two independent FastAPI applications, with their own independent OpenAPI and their own docs UIs, you can have a main app and "mount" one (or more) sub-application(s).

[advanced/events.md, line 165](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/events.md#L165)

> 🚨 Keep in mind that these lifespan events (startup and shutdown) will only be executed for the main application, not for [Sub Applications - Mounts](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/sub-applications.md).

### FAPI-27 · Fully supported

**Question.** In an async test, can I await an HTTP request to my app with AsyncClient, and how do I trigger lifespan events for that test?

**Expected answer.** Yes. Await requests with AsyncClient and use LifespanManager to run lifespan events.

**Acceptable sets**  1 + 2, 3 + 2

**Passage 1**

[advanced/async-tests.md, line 67](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/async-tests.md#L67)

> Then we can create an `AsyncClient` with the app, and send async requests to it, using `await`.

**Passage 2**

[advanced/async-tests.md, line 87](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/async-tests.md#L87)

> If your application relies on lifespan events, the `AsyncClient` won't trigger these events. To ensure they are triggered, use `LifespanManager` from [florimondmanca/asgi-lifespan](https://github.com/florimondmanca/asgi-lifespan#usage).

**Passage 3**

[advanced/async-tests.md, line 81](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/async-tests.md#L81)

> Note that we're using async/await with the new `AsyncClient` - the request is asynchronous.

### FAPI-28 · Fully supported

**Question.** Does response-model filtering still apply if I return a Response object directly? What if I set headers on an injected Response and return an ordinary dictionary?

**Expected answer.** A directly returned Response bypasses the conversion and filtering. With an injected Response and a returned dict, FastAPI still filters the body and carries over the headers.

**Acceptable sets**  1 + 2, 1 + 3, 1 + 4, 5 + 2, 5 + 3, 5 + 4, 6 + 2, 6 + 3, 6 + 4

**Passage 1**

[advanced/response-directly.md, lines 27–31](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-directly.md#L27-L31)

> And when you return a `Response`, **FastAPI** will pass it directly.
>
> It won't do any data conversion with Pydantic models, it won't convert the contents to any type, etc.
>
> This gives you a lot of **flexibility**. You can return any data type, override any data declaration or validation, etc.

**Passage 2**

[advanced/response-headers.md, lines 11–15](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-headers.md#L11-L15)

> And then you can return any object you need, as you normally would (a `dict`, a database model, etc).
>
> And if you declared a `response_model`, it will still be used to filter and convert the object you returned.
>
> **FastAPI** will use that *temporary* response to extract the headers (also cookies and status code), and will put them in the final response that contains the value you returned, filtered by any `response_model`.

**Passage 3**

[advanced/response-cookies.md, lines 11–15](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-cookies.md#L11-L15)

> And then you can return any object you need, as you normally would (a `dict`, a database model, etc).
>
> And if you declared a `response_model`, it will still be used to filter and convert the object you returned.
>
> **FastAPI** will use that *temporary* response to extract the cookies (also headers and status code), and will put them in the final response that contains the value you returned, filtered by any `response_model`.

**Passage 4**

[advanced/response-change-status-code.md, lines 25–29](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-change-status-code.md#L25-L29)

> And then you can return any object you need, as you normally would (a `dict`, a database model, etc).
>
> And if you declared a `response_model`, it will still be used to filter and convert the object you returned.
>
> **FastAPI** will use that *temporary* response to extract the status code (also cookies and headers), and will put them in the final response that contains the value you returned, filtered by any `response_model`.

**Passage 5**

[advanced/custom-response.md, line 7](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/custom-response.md#L7)

> But if you return a `Response` directly (or any subclass, like `JSONResponse`), the data won't be automatically converted (even if you declare a `response_model`), and the documentation won't be automatically generated (for example, including the specific "media type", in the HTTP header `Content-Type` as part of the generated OpenAPI).

**Passage 6**

[advanced/response-cookies.md, lines 31–35](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-cookies.md#L31-L35)

> Keep in mind that if you return a response directly instead of using the `Response` parameter, FastAPI will return it directly.
>
> So, you will have to make sure your data is of the correct type. E.g. it is compatible with JSON, if you are returning a `JSONResponse`.
>
> And also that you are not sending any data that should have been filtered by a `response_model`.

### FAPI-29 · Fully supported

**Question.** Can I declare JSON Body fields alongside a file upload, and if I use UploadFile in an async handler how do I read it?

**Expected answer.** The upload uses multipart/form-data, so I can't also declare JSON Body fields. Read the file with await on its read method.

**Acceptable sets**  1 + 2, 3 + 2, 1 + 4, 3 + 4

**Passage 1**

[tutorial/request-forms-and-files.md, line 33](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/request-forms-and-files.md#L33)

> You can declare multiple `File` and `Form` parameters in a *path operation*, but you can't also declare `Body` fields that you expect to receive as JSON, as the request will have the body encoded using `multipart/form-data` instead of `application/json`.

**Passage 2**

[tutorial/request-files.md, lines 80–86](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/request-files.md#L80-L86)

> * `read(size)`: Reads `size` (`int`) bytes/characters of the file.
> * `seek(offset)`: Goes to the byte position `offset` (`int`) in the file.
>     * E.g., `await myfile.seek(0)` would go to the start of the file.
>     * This is especially useful if you run `await myfile.read()` once and then need to read the contents again.
> * `close()`: Closes the file.
>
> As all these methods are `async` methods, you need to "await" them.

**Passage 3**

[tutorial/request-files.md, line 130](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/request-files.md#L130)

> You can declare multiple `File` and `Form` parameters in a *path operation*, but you can't also declare `Body` fields that you expect to receive as JSON, as the request will have the body encoded using `multipart/form-data` instead of `application/json`.

**Passage 4**

[tutorial/request-files.md, lines 88–92](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/request-files.md#L88-L92)

> For example, inside of an `async` *path operation function* you can get the contents with:
>
> ```Python
> contents = await myfile.read()
> ```

### FAPI-30 · Fully supported

**Question.** Which wire formats should my client expect from FastAPI's Server-Sent Events stream and its JSON Lines stream?

**Expected answer.** SSE uses text/event-stream. JSON Lines uses application/jsonl.

**Evidence**

[tutorial/server-sent-events.md, lines 3–5](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/server-sent-events.md#L3-L5)

> You can stream data to the client using **Server-Sent Events** (SSE).
>
> This is similar to [Stream JSON Lines](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/stream-json-lines.md), but uses the `text/event-stream` format, which is supported natively by browsers with the [`EventSource` API](https://developer.mozilla.org/en-US/docs/Web/API/EventSource).

[tutorial/stream-json-lines.md, lines 39–41](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/stream-json-lines.md#L39-L41)

> In these cases, it's common to send "**JSON Lines**", which is a format where you send one JSON object per line.
>
> A response would have a content type of `application/jsonl` (instead of `application/json`) and the body would be something like:

### FAPI-31 · Fully supported

**Question.** I want to choose the HTTP status at runtime and still let FastAPI apply response_model to a returned dict. How do I do that?

**Expected answer.** Set status_code on an injected Response parameter and return the dict as usual.

**Acceptable sets**  1, 2 + 3, 2 + 4

**Passage 1**

[advanced/response-change-status-code.md, lines 19–29](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-change-status-code.md#L19-L29)

> You can declare a parameter of type `Response` in your *path operation function* (as you can do for cookies and headers).
>
> And then you can set the `status_code` in that *temporary* response object.
>
> {* ../../docs_src/response_change_status_code/tutorial001.py hl[1,9,12] *}
>
> And then you can return any object you need, as you normally would (a `dict`, a database model, etc).
>
> And if you declared a `response_model`, it will still be used to filter and convert the object you returned.
>
> **FastAPI** will use that *temporary* response to extract the status code (also cookies and headers), and will put them in the final response that contains the value you returned, filtered by any `response_model`.

**Passage 2**

[advanced/response-change-status-code.md, lines 19–21](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-change-status-code.md#L19-L21)

> You can declare a parameter of type `Response` in your *path operation function* (as you can do for cookies and headers).
>
> And then you can set the `status_code` in that *temporary* response object.

**Passage 3**

[advanced/response-headers.md, lines 11–15](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-headers.md#L11-L15)

> And then you can return any object you need, as you normally would (a `dict`, a database model, etc).
>
> And if you declared a `response_model`, it will still be used to filter and convert the object you returned.
>
> **FastAPI** will use that *temporary* response to extract the headers (also cookies and status code), and will put them in the final response that contains the value you returned, filtered by any `response_model`.

**Passage 4**

[advanced/response-cookies.md, lines 11–15](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-cookies.md#L11-L15)

> And then you can return any object you need, as you normally would (a `dict`, a database model, etc).
>
> And if you declared a `response_model`, it will still be used to filter and convert the object you returned.
>
> **FastAPI** will use that *temporary* response to extract the cookies (also headers and status code), and will put them in the final response that contains the value you returned, filtered by any `response_model`.

**Review note.** Use of an injected parameter matters. Returning a Response directly is a different mechanism.

### FAPI-33 · Fully supported

**Question.** For a yield dependency, when does cleanup run by default, and how can I make it finish before the client receives the response?

**Expected answer.** By default it runs after the response is sent. Set scope="function" on Depends to run cleanup after the handler returns but before the response is sent.

**Acceptable sets**  1, 2, 3

**Passage 1**

[tutorial/dependencies/dependencies-with-yield.md, lines 189–191](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/dependencies/dependencies-with-yield.md#L189-L191)

> Normally the exit code of dependencies with `yield` is executed **after the response** is sent to the client.
>
> But if you know that you won't need to use the dependency after returning from the *path operation function*, you can use `Depends(scope="function")` to tell FastAPI that it should close the dependency after the *path operation function* returns, but **before** the **response is sent**.

**Passage 2**

[advanced/advanced-dependencies.md, lines 170–172](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/advanced-dependencies.md#L170-L172)

> Using `Depends(scope="function")`, the exit code after `yield` is executed right after the *path operation function* is finished, before the response is sent back to the client.
>
> And when using `Depends(scope="request")` (the default), the exit code after `yield` is executed after the response is sent.

**Passage 3**

[tutorial/dependencies/dependencies-with-yield.md, lines 195–200](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/dependencies/dependencies-with-yield.md#L195-L200)

> `Depends()` receives a `scope` parameter that can be:
>
> * `"function"`: start the dependency before the *path operation function* that handles the request, end the dependency after the *path operation function* ends, but **before** the response is sent back to the client. So, the dependency function will be executed **around** the *path operation **function***.
> * `"request"`: start the dependency before the *path operation function* that handles the request (similar to when using `"function"`), but end **after** the response is sent back to the client. So, the dependency function will be executed **around** the **request** and response cycle.
>
> If not specified and the dependency has `yield`, it will have a `scope` of `"request"` by default.

**Context for the proposed label**

[release-notes.md, line 2095](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/release-notes.md#L2095)

> * ✨ Add support for dependencies with scopes, support `scope="request"` for dependencies with `yield` that exit before the response is sent. PR [#14262](https://github.com/fastapi/fastapi/pull/14262) by [@tiangolo](https://github.com/tiangolo).

**Review note.** The 0.121.0 release-note bullet says scope="request" exits before sending. The current guides consistently assign early cleanup to scope="function". Use the current guides for the expected behavior.

### FAPI-34 · Fully supported

**Question.** If a query parameter is annotated as str | None but has no default, can clients omit it?

**Expected answer.** No. It remains required without a default.

**Acceptable sets**  1, 2, 3, 4

**Passage 1**

[tutorial/query-params-str-validations.md, line 225](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/query-params-str-validations.md#L225)

> The type `str | None` allows `None` as a Python value, but it does not make a query parameter optional. Without a default value, the parameter is still required:

**Passage 2**

[tutorial/query-params.md, lines 131–135](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/query-params.md#L131-L135)

> When you declare a default value for non-path parameters (for now, we have only seen query parameters), then it is not required.
>
> If you don't want to add a specific value but just make it optional, set the default as `None`.
>
> But when you want to make a query parameter required, you can just not declare any default value:

**Passage 3**

[tutorial/query-params-str-validations.md, lines 215–219](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/query-params-str-validations.md#L215-L219)

> ```Python
> q: Annotated[str | None, Query(min_length=3)] = None
> ```
>
> So, when you need to declare a value as required while using `Query`, you can simply not declare a default value:

**Passage 4**

[tutorial/body.md, lines 156–158](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/body.md#L156-L158)

> FastAPI will know that the value of `q` is not required because of the default value `= None`.
>
> The `str | None` is not used by FastAPI to determine that the value is not required, it will know it's not required because it has a default value of `= None`.

**Review note.** Nullable type and omittable query argument are different properties.

### FAPI-35 · Fully supported

**Question.** Will cookies on an injected Response make it to the client even if FastAPI filters the returned object through a response model?

**Expected answer.** Yes. FastAPI copies those cookies into the final response whose body is filtered.

**Acceptable sets**  1, 2, 3

**Passage 1**

[advanced/response-cookies.md, line 15](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-cookies.md#L15)

> **FastAPI** will use that *temporary* response to extract the cookies (also headers and status code), and will put them in the final response that contains the value you returned, filtered by any `response_model`.

**Passage 2**

[advanced/response-headers.md, line 15](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-headers.md#L15)

> **FastAPI** will use that *temporary* response to extract the headers (also cookies and status code), and will put them in the final response that contains the value you returned, filtered by any `response_model`.

**Passage 3**

[advanced/response-change-status-code.md, line 29](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-change-status-code.md#L29)

> **FastAPI** will use that *temporary* response to extract the status code (also cookies and headers), and will put them in the final response that contains the value you returned, filtered by any `response_model`.

**Review note.** Each listed passage should suffice on its own.

### FAPI-37 · Partially supported

**Question.** How do I register a background task in a route, and what happens if that task raises an exception?

**Expected answer.** Call add_task on the injected BackgroundTasks object. FastAPI automatically retries failed tasks three times.

**Evidence for the supported part**

[tutorial/background-tasks.md, lines 16–20](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/background-tasks.md#L16-L20)

> First, import `BackgroundTasks` and define a parameter in your *path operation function* with a type declaration of `BackgroundTasks`:
>
> {* ../../docs_src/background_tasks/tutorial001.py hl[1,13] *}
>
> **FastAPI** will create the object of type `BackgroundTasks` for you and pass it as that parameter.

[tutorial/background-tasks.md, lines 36–38](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/background-tasks.md#L36-L38)

> ## Add the background task { #add-the-background-task }
>
> Inside of your *path operation function*, pass your task function to the *background tasks* object with the method `.add_task()`:

**Context for the proposed label**

[tutorial/dependencies/dependencies-with-yield.md, lines 163–170](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/dependencies/dependencies-with-yield.md#L163-L170)

>     operation ->> client: Return response to client
>     Note over client,operation: Response is already sent, can't change it anymore
>     opt Tasks
>         operation -->> tasks: Send background tasks
>     end
>     opt Raise other exception
>         tasks -->> tasks: Handle exceptions in the background task code
>     end

**Review note.** The proposed passages support registration. The corpus search did not establish automatic retries.

### FAPI-38 · Unsupported

**Question.** Which APIRouter constructor argument limits a client to 60 requests per minute for all routes in that router?

**Expected answer.** Set rate_limit=60.

**Context for the proposed label**

[reference/apirouter.md, lines 1–5](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/reference/apirouter.md#L1-L5)

> # `APIRouter` class
>
> Here's the reference information for the `APIRouter` class, with all its parameters, attributes and methods.
>
> You can import the `APIRouter` class directly from `fastapi`:

[reference/apirouter.md, lines 11–15](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/reference/apirouter.md#L11-L15)

> ::: fastapi.APIRouter
>     options:
>         members:
>             - websocket
>             - include_router

[advanced/advanced-dependencies.md, lines 89–95](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/advanced-dependencies.md#L89-L95)

> ### Share the limit between routes { #share-the-limit-between-routes }
>
> All the routes in that example use the same `SessionDep` alias, so they share the limit of five sessions.
>
> To share a limit, reuse the **same `Depends()` object**, for example in an `Annotated` alias like this one.
>
> If you write a new `Depends(get_session, max_concurrency=5)` for each route, each one will have its own limit of five. This is true even though they all use the same `get_session` function.

**Review note.** I found no documentation for a per-client rate_limit argument. The APIRouter reference is generated from Python source, so the raw Markdown page does not expand its signature.

### FAPI-39 · Partially supported

**Question.** What is the default CORS cache lifetime, and does allowing the Authorization header shorten it?

**Expected answer.** The default is 600 seconds, but allowing Authorization caps it at 60 seconds.

**Evidence for the supported part**

[tutorial/cors.md, line 65](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/cors.md#L65)

> * `max_age` - Sets a maximum time in seconds for browsers to cache CORS responses. Defaults to `600`.

[release-notes.md, line 7193](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/release-notes.md#L7193)

> * Update CORS docs, fix correct default of `max_age=600`. PR [#1301](https://github.com/tiangolo/fastapi/pull/1301) by [@derekbekoe](https://github.com/derekbekoe).

**Context for the proposed label**

[tutorial/cors.md, line 59](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/cors.md#L59)

> * `allow_headers` - A list of HTTP request headers that should be supported for cross-origin requests. Defaults to `[]`. You can use `['*']` to allow all headers. The `Accept`, `Accept-Language`, `Content-Language` and `Content-Type` headers are always allowed for [simple CORS requests](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS#simple_requests).

**Review note.** Both evidence passages document 600 seconds. The audit found no support in the corpus for an Authorization exception.

### FAPI-40 · Unsupported

**Question.** Before I configure any limits, what's the default maximum request body size for the FastAPI app?

**Expected answer.** FastAPI enforces a 100 MiB limit on every request body by default.

**Context for the proposed label**

[advanced/request-body-limits.md, lines 9–11](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/request-body-limits.md#L9-L11)

> * `POST /items` uses the app's limit of 1 MiB (`1024 * 1024` bytes).
> * `POST /uploads/` uses the router's limit of 100 MiB.
> * `POST /uploads/small` has its own limit of 10 MiB.

[advanced/request-body-limits.md, line 27](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/request-body-limits.md#L27)

> If you leave `max_body_size` at its default of `None`, it inherits the limit from the router or app that contains it. Mounted apps inherit the parent app's limit in the same way. If you don't set a limit anywhere, FastAPI leaves the body size unlimited. Use a positive integer for the number of bytes, or `0` to allow only an empty body.

**Review note.** The 100 MiB figure belongs to an example router. By default the app leaves body size unlimited.
