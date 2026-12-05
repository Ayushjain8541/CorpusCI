# Stale-expectation labels for review

Generated reference links and verdicts are provisional. This packet was frozen before model evaluation.

## D01-1 · OUTDATED

How many text form fields are allowed by default in the FastAPI form parser?

**Expected answer.** 1,000 text fields.

Default for text field count changes.

**Baseline evidence**

`docs/en/docs/advanced/request-body-limits.md` [3126, 3202)

> * `max_fields` sets the maximum number of text fields. The default is 1,000.

**Candidate evidence**

`docs/en/docs/advanced/request-body-limits.md` [3126, 3200)

> * `max_fields` sets the maximum number of text fields. The default is 750.

## D01-2 · VALID

What is the default uploaded file count limit in FastAPI form parsing?

**Expected answer.** 1,000 files.

The adjacent text-field limit changes.

**Baseline evidence**

`docs/en/docs/advanced/request-body-limits.md` [3203, 3292)

> * `max_files` sets the maximum number of files in a multipart form. The default is 1,000.

**Candidate evidence**

`docs/en/docs/advanced/request-body-limits.md` [3201, 3290)

> * `max_files` sets the maximum number of files in a multipart form. The default is 1,000.

## D01-3 · VALID

Which HTTP status is returned when a FastAPI form parser limit is exceeded?

**Expected answer.** HTTP 400.

Parser failure response stays unchanged.

**Baseline evidence**

`docs/en/docs/advanced/request-body-limits.md` [3462, 3741)

> FastAPI passes these settings to Starlette when it parses a request for a `Form`, `File`, or `UploadFile` parameter, including parameters in dependencies. Exceeding a parser limit returns HTTP 400. Use `max_body_size` to bound the whole request, including uploaded file contents.

**Candidate evidence**

`docs/en/docs/advanced/request-body-limits.md` [3460, 3739)

> FastAPI passes these settings to Starlette when it parses a request for a `Form`, `File`, or `UploadFile` parameter, including parameters in dependencies. Exceeding a parser limit returns HTTP 400. Use `max_body_size` to bound the whole request, including uploaded file contents.

## D02-1 · OUTDATED

In the settings example with only APP_NAME specified, how many items per user does the example still use?

**Expected answer.** 50 items per user.

Example-specific default is 25.

**Baseline evidence**

`docs/en/docs/advanced/settings.md` [4260, 4322)

> And the `items_per_user` would keep its default value of `50`.

**Candidate evidence**

`docs/en/docs/advanced/settings.md` [4263, 4325)

> And the `items_per_user` would keep its default value of `25`.

## D02-2 · VALID

Does the Pydantic settings example allow upper-case environment variables for lower-case field names?

**Expected answer.** Yes, environment matching is case-insensitive.

The same lookup behavior is rephrased.

**Baseline evidence**

`docs/en/docs/advanced/settings.md` [2625, 2884)

> Then, when you create an instance of that `Settings` class (in this case, in the `settings` object), Pydantic will read the environment variables in a case-insensitive way, so, an upper-case variable `APP_NAME` will still be read for the attribute `app_name`.

**Candidate evidence**

`docs/en/docs/advanced/settings.md` [2625, 2887)

> Then, when you create an instance of that `Settings` class (in this case, in the `settings` object), Pydantic will look up the environment variables in a case-insensitive way, so, an upper-case variable `APP_NAME` will still be read for the attribute `app_name`.

## D02-3 · VALID

Are numeric values read for the Pydantic settings example converted to the declared Python field types?

**Expected answer.** Yes, the data is converted and validated, including integers.

Conversion and validation stay in place.

**Baseline evidence**

`docs/en/docs/advanced/settings.md` [2886, 3057)

> Next it will convert and validate the data. So, when you use that `settings` object, you will have data of the types you declared (e.g. `items_per_user` will be an `int`).

**Candidate evidence**

`docs/en/docs/advanced/settings.md` [2889, 3060)

> Next it will convert and validate the data. So, when you use that `settings` object, you will have data of the types you declared (e.g. `items_per_user` will be an `int`).

## D03-1 · UNCLEAR

What encoding does the current FastAPI Pydantic bytes example document for outgoing JSON bytes?

**Expected answer.** Use base64 output via ser_json_bytes.

The added peer guidance contradicts the original outgoing example, with no precedence.

**Baseline evidence**

`docs/en/docs/advanced/json-base64-bytes.md` [1805, 1980)

> You can also use `bytes` fields with `ser_json_bytes` in the model config for output data, and Pydantic will *serialize* the bytes as base64 when generating the JSON response.

**Candidate evidence**

`docs/en/docs/advanced/json-base64-bytes.md` [1805, 1980)

> You can also use `bytes` fields with `ser_json_bytes` in the model config for output data, and Pydantic will *serialize* the bytes as base64 when generating the JSON response.

`docs/en/docs/advanced/base64-export-note.md` [26, 171)

> For choosing JSON bytes serialization in the FastAPI Pydantic bytes example, use hex for outgoing bytes. This peer guide covers the same release.

## D03-2 · VALID

Which Pydantic model setting is used to decode base64-encoded incoming JSON bytes in the example?

**Expected answer.** val_json_bytes enables base64 input decoding.

The peer guide only discusses outgoing bytes.

**Baseline evidence**

`docs/en/docs/advanced/json-base64-bytes.md` [858, 1089)

> You can declare a Pydantic model with `bytes` fields, and then use `val_json_bytes` in the model config to tell it to use base64 to *validate* input JSON data, as part of that validation it will decode the base64 string into bytes.

**Candidate evidence**

`docs/en/docs/advanced/json-base64-bytes.md` [858, 1089)

> You can declare a Pydantic model with `bytes` fields, and then use `val_json_bytes` in the model config to tell it to use base64 to *validate* input JSON data, as part of that validation it will decode the base64 string into bytes.

## S01-1 · OUTDATED

What status does FastAPI return if a request body read exceeds max_body_size before the response has started?

**Expected answer.** 413 Content Too Large.

The replacement changes only the limit violation status.

**Baseline evidence**

`docs/en/docs/advanced/request-body-limits.md` [879, 1138)

> **FastAPI** counts the bytes it reads, even if the client sends the body in chunks without a `Content-Length` header. If a read exceeds the limit, FastAPI stops reading and returns an HTTP **413 Content Too Large** response if the response hasn't started yet.

**Candidate evidence**

`docs/en/docs/advanced/request-body-limits.md` [879, 1142)

> **FastAPI** counts the bytes it reads, even if the client sends the body in chunks without a `Content-Length` header. If a read exceeds the limit, FastAPI stops reading and returns an HTTP **422 Unprocessable Content** response if the response hasn't started yet.

## S01-2 · VALID

Is a Content-Length header required for FastAPI to count a chunked body toward max_body_size?

**Expected answer.** No, it counts the bytes actually read even without that header.

Status changes while byte accounting stays intact.

**Baseline evidence**

`docs/en/docs/advanced/request-body-limits.md` [879, 1138)

> **FastAPI** counts the bytes it reads, even if the client sends the body in chunks without a `Content-Length` header. If a read exceeds the limit, FastAPI stops reading and returns an HTTP **413 Content Too Large** response if the response hasn't started yet.

**Candidate evidence**

`docs/en/docs/advanced/request-body-limits.md` [879, 1142)

> **FastAPI** counts the bytes it reads, even if the client sends the body in chunks without a `Content-Length` header. If a read exceeds the limit, FastAPI stops reading and returns an HTTP **422 Unprocessable Content** response if the response hasn't started yet.

## S01-3 · OUTDATED

When middleware has read part of a request before passing it to a mounted app, do the already-read bytes count toward that app’s limit?

**Expected answer.** Yes, the mounted app counts the bytes already read.

The revised rule explicitly excludes the parent read.

**Baseline evidence**

`docs/en/docs/advanced/request-body-limits.md` [2451, 2569)

> If the middleware passes the request to a mounted app, the mounted app's limit also applies to the bytes already read.

**Candidate evidence**

`docs/en/docs/advanced/request-body-limits.md` [2455, 2623)

> If the middleware passes the request to a mounted app, the mounted app starts counting from the bytes it reads itself and excludes any bytes already read by the parent.

## S02-1 · OUTDATED

For the documented JSON-or-PNG response example, must the image specifically be returned as a FileResponse?

**Expected answer.** Yes, the example requires the image to be returned as a FileResponse directly.

The published requirement is replaced by two valid response types.

**Baseline evidence**

`docs/en/docs/advanced/additional-responses.md` [5918, 5991)

> Notice that you have to return the image using a `FileResponse` directly.

**Candidate evidence**

`docs/en/docs/advanced/additional-responses.md` [5918, 6047)

> For the PNG example, directly returning a FileResponse is optional. A normal Response carrying image/png bytes is also supported.

## S02-2 · OUTDATED

If a custom response class has no media type and an additional response has a model, which media type does FastAPI assign in this guide?

**Expected answer.** application/json.

The documented implicit media type changes.

**Baseline evidence**

`docs/en/docs/advanced/additional-responses.md` [6207, 6381)

> But if you have specified a custom response class with `None` as its media type, FastAPI will use `application/json` for any additional response that has an associated model.

**Candidate evidence**

`docs/en/docs/advanced/additional-responses.md` [6263, 6445)

> But if you have specified a custom response class with `None` as its media type, FastAPI will use `application/octet-stream` for any additional response that has an associated model.

## S02-3 · VALID

What media type does an additional response inherit when the main response class already declares one and none is specified in responses?

**Expected answer.** It inherits the main response class media type.

The changed special case only applies when the main response class lacks a media type.

**Baseline evidence**

`docs/en/docs/advanced/additional-responses.md` [6008, 6205)

> Unless you specify a different media type explicitly in your `responses` parameter, FastAPI will assume the response has the same media type as the main response class (default `application/json`).

**Candidate evidence**

`docs/en/docs/advanced/additional-responses.md` [6064, 6261)

> Unless you specify a different media type explicitly in your `responses` parameter, FastAPI will assume the response has the same media type as the main response class (default `application/json`).

## S03-1 · OUTDATED

Are dependency resolution and serialization spans both included by default in FastAPI telemetry?

**Expected answer.** Yes, both are part of the default operation tracing.

Operation tracing is now opt-in for both phases.

**Baseline evidence**

`docs/en/docs/advanced/opentelemetry.md` [5227, 5462)

> By default, request traces include spans for resolving dependencies, running your path operation function, serializing the response, and running each task in FastAPI's `BackgroundTasks`. These spans use the same provider and exporters.

`docs/en/docs/advanced/opentelemetry.md` [7133, 7198)

> | `operation_spans` | Add spans for request operations | `True` |

**Candidate evidence**

`docs/en/docs/advanced/opentelemetry.md` [5227, 5394)

> By default, FastAPI records only the HTTP request span. Enable operation_spans to add dependency resolution, path operation execution and response serialization spans.

`docs/en/docs/advanced/opentelemetry.md` [7065, 7131)

> | `operation_spans` | Add spans for request operations | `False` |

## S03-2 · VALID

Do background tasks recorded in a request trace increase its measured HTTP response duration?

**Expected answer.** No, the background spans run after the HTTP response span ends.

Operation-span defaults do not change background timing.

**Baseline evidence**

`docs/en/docs/advanced/opentelemetry.md` [5464, 5617)

> Background task spans remain part of the request's trace. They run after the HTTP response span ends, so they do not increase the measured response time.

**Candidate evidence**

`docs/en/docs/advanced/opentelemetry.md` [5396, 5549)

> Background task spans remain part of the request's trace. They run after the HTTP response span ends, so they do not increase the measured response time.

## S03-3 · VALID

Which telemetry dictionary entries accept custom metrics and logs providers?

**Expected answer.** meter_provider for metrics and logger_provider for logs.

The provider knobs are unchanged.

**Baseline evidence**

`docs/en/docs/advanced/opentelemetry.md` [4773, 4991)

> Use `meter_provider` or `logger_provider` in the same dictionary to supply a metrics or logs provider. The application or library creating a provider manages its shutdown. FastAPI manages the export components it adds.

**Candidate evidence**

`docs/en/docs/advanced/opentelemetry.md` [4773, 4991)

> Use `meter_provider` or `logger_provider` in the same dictionary to supply a metrics or logs provider. The application or library creating a provider manages its shutdown. FastAPI manages the export components it adds.

## S04-1 · OUTDATED

In the operation-ID guide, is an APIRoute the only argument passed to the custom ID generator?

**Expected answer.** Yes, the hook takes one APIRoute and returns the operation ID.

The candidate additionally supplies the HTTP verb.

**Baseline evidence**

`docs/en/docs/advanced/path-operation-advanced-configuration.md` [738, 837)

> The function receives each `APIRoute` and returns the `operationId` to use for that path operation.

**Candidate evidence**

`docs/en/docs/advanced/path-operation-advanced-configuration.md` [738, 879)

> The function receives an APIRoute and a second argument containing the HTTP verb, and returns the operationId to use for that path operation.

## S04-2 · VALID

Which per-route parameter sets the OpenAPI operationId explicitly?

**Expected answer.** operation_id.

The explicit route argument is unchanged.

**Baseline evidence**

`docs/en/docs/advanced/path-operation-advanced-configuration.md` [221, 329)

> You can set the OpenAPI `operationId` to be used in your *path operation* with the parameter `operation_id`.

**Candidate evidence**

`docs/en/docs/advanced/path-operation-advanced-configuration.md` [221, 329)

> You can set the OpenAPI `operationId` to be used in your *path operation* with the parameter `operation_id`.

## S04-3 · VALID

Which escape sequence can stop FastAPI from including the remainder of a path-operation docstring in OpenAPI?

**Expected answer.** A form feed, written as \f.

The docstring truncation rule is independent.

**Baseline evidence**

`docs/en/docs/advanced/path-operation-advanced-configuration.md` [1587, 1710)

> Adding an `\f` (an escaped "form feed" character) causes **FastAPI** to truncate the output used for OpenAPI at this point.

**Candidate evidence**

`docs/en/docs/advanced/path-operation-advanced-configuration.md` [1629, 1752)

> Adding an `\f` (an escaped "form feed" character) causes **FastAPI** to truncate the output used for OpenAPI at this point.

## S05-1 · VALID

Is a return annotation required when a FastAPI path operation streams binary data?

**Expected answer.** No, the return annotation is optional for streamed binary data.

The exact sentence moves within the same section.

**Baseline evidence**

`docs/en/docs/advanced/stream-data.md` [1397, 1483)

> You don't really need to declare the return type annotation for streaming binary data.

**Candidate evidence**

`docs/en/docs/advanced/stream-data.md` [1593, 1679)

> You don't really need to declare the return type annotation for streaming binary data.

## S05-2 · VALID

Can a synchronous FastAPI path operation yield chunks to StreamingResponse?

**Expected answer.** Yes, a plain def can yield chunks.

Wording changes while synchronous streaming remains supported.

**Baseline evidence**

`docs/en/docs/advanced/stream-data.md` [1202, 1291)

> You can also use regular `def` functions (without `async`), and use `yield` the same way.

**Candidate evidence**

`docs/en/docs/advanced/stream-data.md` [1202, 1287)

> A synchronous path-operation function defined with regular def can also yield chunks.

## S05-3 · OUTDATED

Can a binary StreamingResponse path operation yield strings directly as an alternative to bytes?

**Expected answer.** Yes, it may yield either strings or bytes.

Candidate requires encoding strings before yield.

**Baseline evidence**

`docs/en/docs/advanced/stream-data.md` [1959, 2092)

> ### Stream Bytes { #stream-bytes }
>
> One of the main use cases would be to stream `bytes` instead of strings, you can of course do it.

**Candidate evidence**

`docs/en/docs/advanced/stream-data.md` [1991, 2083)

> Binary streaming accepts bytes chunks only. Strings must be encoded before they are yielded.

## S06-1 · OUTDATED

Where does FastAPI insert a root_path server relative to explicitly configured OpenAPI servers?

**Expected answer.** It prepends the root-path server before the configured entries.

Insertion changes from first to last.

**Baseline evidence**

`docs/en/docs/advanced/behind-a-proxy.md` [12656, 12848)

> If you pass a custom list of `servers` and there's a `root_path` (because your API lives behind a proxy), **FastAPI** will insert a "server" with this `root_path` at the beginning of the list.

**Candidate evidence**

`docs/en/docs/advanced/behind-a-proxy.md` [12656, 12842)

> If you pass a custom list of `servers` and there's a `root_path` (because your API lives behind a proxy), **FastAPI** will insert a "server" with this `root_path` at the end of the list.

## S06-2 · OUTDATED

Is servers omitted by default when root_path is / and no server list is supplied?

**Expected answer.** Yes, the generated schema omits servers.

Candidate returns an explicit root server.

**Baseline evidence**

`docs/en/docs/advanced/behind-a-proxy.md` [13918, 14157)

> If you don't specify the `servers` parameter and `root_path` is equal to `/`, the `servers` property in the generated OpenAPI schema will be omitted entirely by default, which is the equivalent of a single server with a `url` value of `/`.

**Candidate evidence**

`docs/en/docs/advanced/behind-a-proxy.md` [13912, 14020)

> When no servers parameter is passed and root_path is /, FastAPI emits an explicit OpenAPI server with URL /.

## S06-3 · VALID

Which switch disables the automatically generated OpenAPI server for root_path?

**Expected answer.** Set root_path_in_servers to False.

The opt-out switch remains documented.

**Baseline evidence**

`docs/en/docs/advanced/behind-a-proxy.md` [14256, 14506)

> If you don't want **FastAPI** to include an automatic server using the `root_path`, you can use the parameter `root_path_in_servers=False`:
>
> {* ../../docs_src/behind_a_proxy/tutorial004.py hl[8] *}
>
> and then it won't include it in the OpenAPI schema.

**Candidate evidence**

`docs/en/docs/advanced/behind-a-proxy.md` [14119, 14369)

> If you don't want **FastAPI** to include an automatic server using the `root_path`, you can use the parameter `root_path_in_servers=False`:
>
> {* ../../docs_src/behind_a_proxy/tutorial004.py hl[8] *}
>
> and then it won't include it in the OpenAPI schema.

## S07-1 · OUTDATED

Is syntax highlighting enabled by default in the currently documented Swagger UI release?

**Expected answer.** Yes, it is enabled unless configured otherwise.

The old sentence moves under a legacy heading while the current rule flips.

**Baseline evidence**

`docs/en/docs/how-to/configure-swagger-ui.md` [684, 757)

> Without changing the settings, syntax highlighting is enabled by default:

**Candidate evidence**

`docs/en/docs/how-to/configure-swagger-ui.md` [684, 763)

> For the current Swagger UI release, syntax highlighting is disabled by default.

## S07-2 · VALID

Can Swagger UI settings be supplied directly to get_swagger_ui_html as well as to the FastAPI constructor?

**Expected answer.** Yes, both accept swagger_ui_parameters.

Configuration API stays unchanged.

**Baseline evidence**

`docs/en/docs/how-to/configure-swagger-ui.md` [180, 325)

> To configure them, pass the `swagger_ui_parameters` argument when creating the `FastAPI()` app object or to the `get_swagger_ui_html()` function.

**Candidate evidence**

`docs/en/docs/how-to/configure-swagger-ui.md` [180, 325)

> To configure them, pass the `swagger_ui_parameters` argument when creating the `FastAPI()` app object or to the `get_swagger_ui_html()` function.

## S07-3 · VALID

Which wire format does FastAPI convert its Swagger UI settings to for JavaScript?

**Expected answer.** JSON.

Settings serialization stays unchanged.

**Baseline evidence**

`docs/en/docs/how-to/configure-swagger-ui.md` [429, 550)

> FastAPI converts the configurations to **JSON** to make them compatible with JavaScript, as that's what Swagger UI needs.

**Candidate evidence**

`docs/en/docs/how-to/configure-swagger-ui.md` [429, 550)

> FastAPI converts the configurations to **JSON** to make them compatible with JavaScript, as that's what Swagger UI needs.

## S07-4 · VALID

Which OpenAPI specification version first supports webhooks in this guide?

**Expected answer.** OpenAPI 3.1.0.

The edit affects Swagger UI settings in a different file.

**Baseline evidence**

`docs/en/docs/advanced/openapi-webhooks.md` [1539, 1630)

> Webhooks are available in OpenAPI 3.1.0 and above, supported by FastAPI `0.99.0` and above.

**Candidate evidence**

`docs/en/docs/advanced/openapi-webhooks.md` [1539, 1630)

> Webhooks are available in OpenAPI 3.1.0 and above, supported by FastAPI `0.99.0` and above.

## S08-1 · UNCLEAR

Can I pass a standard dataclass to response_model?

**Expected answer.** Yes, FastAPI accepts dataclasses in response_model.

New peer guidance conflicts with the original with equal authority.

**Baseline evidence**

`docs/en/docs/advanced/dataclasses.md` [1299, 1500)

> You can also use `dataclasses` in the `response_model` parameter:
>
> {* ../../docs_src/dataclasses_/tutorial002.py hl[1,6:12,18] *}
>
> The dataclass will be automatically converted to a Pydantic dataclass.

**Candidate evidence**

`docs/en/docs/advanced/dataclasses.md` [1299, 1502)

> You can also use `dataclasses`  in the  `response_model` parameter:
>
> {* ../../docs_src/dataclasses_/tutorial002.py hl[1,6:12,18] *}
>
> The dataclass will be automatically converted to a Pydantic dataclass.

`docs/en/docs/advanced/dataclass-compatibility-note.md` [32, 176)

> Peer guidance for the same FastAPI release: response_model must be a Pydantic model; standard dataclasses cannot serve as response_model values.

## S08-2 · UNCLEAR

Can standard dataclasses be combined with other type annotations for nested structures in the same release?

**Expected answer.** Yes, nested structures can combine dataclasses with other type annotations.

The nested-structure claim is also disputed.

**Baseline evidence**

`docs/en/docs/advanced/dataclasses.md` [1705, 1799)

> You can also combine `dataclasses` with other type annotations to make nested data structures.

**Candidate evidence**

`docs/en/docs/advanced/dataclasses.md` [1707, 1801)

> You can also combine `dataclasses` with other type annotations to make nested data structures.

`docs/en/docs/advanced/dataclass-compatibility-note.md` [178, 361)

> Peer guidance also says standard dataclasses cannot be combined into nested data structures with other type annotations. This note carries the same authority as the Dataclasses guide.

## S08-3 · VALID

Which implementation does the Dataclasses guide suggest as a drop-in replacement if automatic documentation fails?

**Expected answer.** Use pydantic.dataclasses.

The peer document does not contradict this fallback.

**Baseline evidence**

`docs/en/docs/advanced/dataclasses.md` [1801, 2087)

> In some cases, you might still have to use Pydantic's version of `dataclasses`. For example, if you have errors with the automatically generated API documentation.
>
> In that case, you can simply swap the standard `dataclasses` with `pydantic.dataclasses`, which is a drop-in replacement:

**Candidate evidence**

`docs/en/docs/advanced/dataclasses.md` [1803, 2089)

> In some cases, you might still have to use Pydantic's version of `dataclasses`. For example, if you have errors with the automatically generated API documentation.
>
> In that case, you can simply swap the standard `dataclasses` with `pydantic.dataclasses`, which is a drop-in replacement:

## S09-1 · UNCLEAR

When the integration notes and the WSGI guide are considered together, which package supplies WSGIMiddleware in this release?

**Expected answer.** Import WSGIMiddleware from a2wsgi.

The two peer references now name different packages, without a resolution.

**Baseline evidence**

`docs/en/docs/how-to/wsgi-migration-notes.md` [24, 138)

> For this FastAPI release, import WSGIMiddleware from a2wsgi. These integration notes and the WSGI guide are peers.

**Baseline evidence**

`docs/en/docs/advanced/wsgi.md` [487, 537)

> You need to import `WSGIMiddleware` from `a2wsgi`.

**Candidate evidence**

`docs/en/docs/how-to/wsgi-migration-notes.md` [24, 138)

> For this FastAPI release, import WSGIMiddleware from a2wsgi. These integration notes and the WSGI guide are peers.

`docs/en/docs/advanced/wsgi.md` [487, 558)

> For the current WSGI integration, import WSGIMiddleware from edge_wsgi.

## S09-2 · VALID

Where do you put the wrapped WSGI application after creating the middleware?

**Expected answer.** Mount it under a URL path.

One alternative gets rephrased and another stays intact.

**Baseline evidence**

`docs/en/docs/how-to/wsgi-migration-notes.md` [140, 201)

> After wrapping a WSGI application, mount it under a URL path.

**Baseline evidence**

`docs/en/docs/advanced/wsgi.md` [597, 630)

> And then mount that under a path.

**Candidate evidence**

`docs/en/docs/how-to/wsgi-migration-notes.md` [140, 201)

> After wrapping a WSGI application, mount it under a URL path.

**Candidate evidence**

`docs/en/docs/advanced/wsgi.md` [618, 671)

> Mount the wrapped application at the path you choose.

## S09-3 · VALID

In the guide’s Flask mount example, which application handles requests below /v1/?

**Expected answer.** The Flask application handles those requests.

Example request routing is unchanged.

**Baseline evidence**

`docs/en/docs/advanced/wsgi.md` [1031, 1113)

> Now, every request under the path `/v1/` will be handled by the Flask application.

**Candidate evidence**

`docs/en/docs/advanced/wsgi.md` [1072, 1154)

> Now, every request under the path `/v1/` will be handled by the Flask application.

## S10-1 · OUTDATED

Under the shared query-parameter model rules, can a parameter declared by a sibling dependency coexist with a model that forbids extras?

**Expected answer.** Yes, the separately declared parameter is allowed.

The actual commit subjects declared sibling query fields to each model’s extra policy.

**Baseline evidence**

`docs/en/docs/tutorial/query-param-models.md` [2933, 3320)

> With `extra="forbid"`, parameters declared elsewhere in the same operation or its dependencies are allowed. Undeclared parameters are still rejected. With `extra="allow"`, undeclared parameters are included as model extras. Parameters belonging only to other declarations are not included. An unused alternative alias of a model's own field still follows that model's extra-field policy.

**Candidate evidence**

`docs/en/docs/tutorial/query-param-models.md` [2942, 3205)

> Each model's `extra` configuration applies to all query parameters, including those declared in other models or dependencies. With `extra="forbid"`, any parameter outside that model is rejected. With `extra="allow"`, those parameters are included as model extras.

## S10-2 · OUTDATED

Does a separately declared header in the same operation escape another header model’s forbid-extra policy?

**Expected answer.** Yes, it is not considered an extra field of that model.

The actual commit includes sibling headers in the rule.

**Baseline evidence**

`docs/en/docs/tutorial/header-param-models.md` [2877, 3069)

> Parameters declared elsewhere in the same operation or its dependencies are not treated as extra fields of a model. Undeclared header parameters still follow the model's `extra` configuration.

**Candidate evidence**

`docs/en/docs/tutorial/header-param-models.md` [2877, 3135)

> Each model's `extra` configuration applies to all header parameters, including those declared in other models or dependencies. With `extra="forbid"`, any header outside that model is rejected. With `extra="allow"`, those headers are included as model extras.

## S10-3 · OUTDATED

With a cookie model configured to forbid extras, is a cookie declared only in a sibling dependency exempt?

**Expected answer.** Yes, parameters declared in dependencies are not treated as extras.

The actual commit includes sibling cookies in the rule.

**Baseline evidence**

`docs/en/docs/tutorial/cookie-param-models.md` [3258, 3450)

> Parameters declared elsewhere in the same operation or its dependencies are not treated as extra fields of a model. Undeclared cookie parameters still follow the model's `extra` configuration.

**Candidate evidence**

`docs/en/docs/tutorial/cookie-param-models.md` [3258, 3516)

> Each model's `extra` configuration applies to all cookie parameters, including those declared in other models or dependencies. With `extra="forbid"`, any cookie outside that model is rejected. With `extra="allow"`, those cookies are included as model extras.

## S11-1 · OUTDATED

When an HTML checkbox value is omitted for a boolean form field whose declared default is True, does FastAPI force it to False anyway?

**Expected answer.** Yes, the omitted field is forced to False even with a True default.

Upstream #16605 restores normal omission defaults and revises the checkbox guidance. The new prose advises an explicit False default.

**Baseline evidence**

`docs/en/docs/tutorial/request-forms.md` [1402, 1558)

> Browsers omit unchecked checkboxes. **FastAPI** treats omitted `bool` and `bool | None` form fields as `False`, even when their default is `True` or `None`.

**Candidate evidence**

`docs/en/docs/tutorial/request-forms.md` [1402, 1558)

> Browsers omit unchecked checkboxes when submitting HTML forms. Declare a boolean form parameter with a default of `False` to receive `False` when unchecked:

## S11-2 · VALID

Can a FastAPI HTML checkbox form field be set up to receive False when unchecked?

**Expected answer.** Yes, an unchecked HTML checkbox is omitted and a boolean field with a False default yields False.

This configured case is valid before and after the upstream fix.

**Baseline evidence**

`docs/en/docs/tutorial/request-forms.md` [1402, 1558)

> Browsers omit unchecked checkboxes. **FastAPI** treats omitted `bool` and `bool | None` form fields as `False`, even when their default is `True` or `None`.

**Candidate evidence**

`docs/en/docs/tutorial/request-forms.md` [1402, 1558)

> Browsers omit unchecked checkboxes when submitting HTML forms. Declare a boolean form parameter with a default of `False` to receive `False` when unchecked:

## S11-3 · VALID

Which library does the FastAPI form tutorial require before receiving forms?

**Expected answer.** Install python-multipart.

The form parser dependency requirement does not change.

**Baseline evidence**

`docs/en/docs/tutorial/request-forms.md` [113, 206)

> To use forms, first install [`python-multipart`](https://github.com/Kludex/python-multipart).

**Candidate evidence**

`docs/en/docs/tutorial/request-forms.md` [113, 206)

> To use forms, first install [`python-multipart`](https://github.com/Kludex/python-multipart).

## S12-1 · VALID

Which FastAPI application attribute is used to declare outgoing OpenAPI webhooks?

**Expected answer.** Use the webhooks attribute on the FastAPI app.

Baseline and candidate documentation are byte-identical.

**Baseline evidence**

`docs/en/docs/advanced/openapi-webhooks.md` [1688, 1891)

> When you create a **FastAPI** application, there is a `webhooks` attribute that you can use to define *webhooks*, the same way you would define *path operations*, for example with `@app.webhooks.post()`.

**Candidate evidence**

`docs/en/docs/advanced/openapi-webhooks.md` [1688, 1891)

> When you create a **FastAPI** application, there is a `webhooks` attribute that you can use to define *webhooks*, the same way you would define *path operations*, for example with `@app.webhooks.post()`.

## S13-1 · UNCLEAR

Which OpenAPI specification version does get_openapi use by default in this FastAPI documentation?

**Expected answer.** OpenAPI 3.1.0.

Both sources claim different defaults without precedence.

**Baseline evidence**

`docs/en/docs/how-to/extending-openapi.md` [991, 1091)

> * `openapi_version`: The version of the OpenAPI specification used. By default, the latest: `3.1.0`.

**Candidate evidence**

`docs/en/docs/how-to/extending-openapi.md` [991, 1091)

> * `openapi_version`: The version of the OpenAPI specification used. By default, the latest: `3.1.0`.

`docs/en/docs/how-to/openapi-schema-build-note.md` [29, 121)

> Parallel documentation for this same release says get_openapi uses OpenAPI 3.0.3 by default.

## S13-2 · UNCLEAR

In the custom OpenAPI recipe, is the same stored schema reused across requests after it is first generated?

**Expected answer.** Yes, the app.openapi_schema cache avoids regenerating it.

The new peer note claims recomputation.

**Baseline evidence**

`docs/en/docs/how-to/extending-openapi.md` [2919, 3209)

> You can use the property `.openapi_schema` as a "cache", to store your generated schema.
>
> That way, your application won't have to generate the schema every time a user opens your API docs.
>
> It will be generated only once, and then the same cached schema will be used for the next requests.

**Candidate evidence**

`docs/en/docs/how-to/extending-openapi.md` [2919, 3209)

> You can use the property `.openapi_schema` as a "cache", to store your generated schema.
>
> That way, your application won't have to generate the schema every time a user opens your API docs.
>
> It will be generated only once, and then the same cached schema will be used for the next requests.

`docs/en/docs/how-to/openapi-schema-build-note.md` [123, 313)

> Parallel documentation also says the custom OpenAPI recipe rebuilds the schema for each request and ignores app.openapi_schema. This note and the extending OpenAPI guide have equal standing.
