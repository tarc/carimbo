using System.Collections;
using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Text.Json.Nodes;
using Carimbo.Llm;
using Microsoft.Extensions.DependencyInjection;
using OpenTelemetry;
using OpenTelemetry.Trace;
using Xunit;
using static Carimbo.Api.Tests.EvalEndpointTests;

namespace Carimbo.Api.Tests;

/// <summary>
/// Success criterion 2 and LLM-03 (D-31) through the real OpenTelemetry pipeline: the Api registers tracing, and
/// every model call of one eval request is exported as one span on the trace id the response reports. The
/// in-memory exporter stands in for the OTLP receiver; the sampler guarantee rests on <c>AlwaysOnSampler</c> set
/// in code, not on the SDK defaults.
/// </summary>
public class TracingWiringTests
{
    private const string InboundTraceId = "4bf92f3577b34da6a3ce929d0e0e4736";
    private const string Sampled = "00-" + InboundTraceId + "-00f067aa0ba902b7-01";
    private const string Unsampled = "00-" + InboundTraceId + "-00f067aa0ba902b7-00";

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private const string TracesVariable = "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT";
    private const string GenericVariable = "OTEL_EXPORTER_OTLP_ENDPOINT";

    // Both variables blanked in the host's own configuration, which overrides the developer's process environment.
    // Every test passes its values this way and never sets a process variable, so parallel tests cannot see each other's.
    private static Dictionary<string, string?> NoExporter() => new()
    {
        [TracesVariable] = string.Empty,
        [GenericVariable] = string.Empty,
    };

    private static Dictionary<string, string?> Endpoints(string? traces = null, string? generic = null)
    {
        var config = NoExporter();
        config[TracesVariable] = traces ?? string.Empty;
        config[GenericVariable] = generic ?? string.Empty;
        return config;
    }

    private static ScriptedGateway HaikuGateway() =>
        new(_ => Task.FromResult(Response(ValidInvoiceJson(), model: "claude-haiku-4-5")));

    private static Task<TestHost> StartAsync(
        ExportedActivities exported,
        ScriptedGateway gateway,
        Dictionary<string, string?>? config = null) =>
        TestHost.StartAsync(
            "Development",
            Key,
            gateway,
            config ?? NoExporter(),
            services => services.ConfigureOpenTelemetryTracerProvider(builder => builder.AddInMemoryExporter(exported)));

    private static Activity[] ModelCalls(ExportedActivities exported, string traceId) =>
        exported.Snapshot()
            .Where(a => a.Source.Name == LlmTelemetry.SourceName && a.TraceId.ToString() == traceId)
            .OrderBy(a => a.StartTimeUtc)
            .ToArray();

    [Fact]
    public async Task One_request_with_no_traceparent_exports_one_chat_span_on_the_response_trace_id()
    {
        var exported = new ExportedActivities();
        await using var host = await StartAsync(exported, HaikuGateway());

        var response = await host.PostAsync(Body(), Key);
        var json = await ReadJsonAsync(response);
        var traceId = (string)json["trace_id"]!;

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        var span = Assert.Single(ModelCalls(exported, traceId));
        Assert.Equal("chat claude-haiku-4-5", span.DisplayName);
        Assert.Equal(ActivityKind.Client, span.Kind);
        Assert.NotEqual(default, span.ParentSpanId);
        Assert.Equal("claude-haiku-4-5", span.GetTagItem(LlmTelemetry.RequestModel));
        Assert.Equal(20L, Convert.ToInt64(span.GetTagItem(LlmTelemetry.UsageOutputTokens)));
        Assert.Equal(
            (string?)json["attempts"]![0]!["cost_usd"],
            (string?)span.GetTagItem(LlmTelemetry.CostUsd));
    }

    [Fact]
    public async Task An_answer_that_fails_validation_every_time_exports_one_span_per_attempt()
    {
        var wrong = ValidInvoiceJson(invoice => invoice["totals"]!["invoice_total"] = "156.00");
        var gateway = new ScriptedGateway(_ => Task.FromResult(Response(wrong, model: "claude-haiku-4-5")));
        var exported = new ExportedActivities();
        await using var host = await StartAsync(exported, gateway);

        var json = await ReadJsonAsync(await host.PostAsync(Body(), Key));
        var traceId = (string)json["trace_id"]!;

        Assert.Equal(3, json["attempts"]!.AsArray().Count);
        var spans = ModelCalls(exported, traceId);
        Assert.Equal(3, spans.Length);
        Assert.Single(spans.Select(s => s.ParentSpanId).Distinct());

        // G-03-1 (D-33): the first span names the extraction prompt only, each repair span also names repair-001.
        Assert.Equal("extract-003", (string?)json["effective"]!["prompt_version"]);
        Assert.Equal("repair-001", (string?)json["effective"]!["repair_prompt_version"]);
        Assert.Equal("extract-003", spans[0].GetTagItem(LlmTelemetry.PromptVersion));
        Assert.Null(spans[0].GetTagItem(LlmTelemetry.RepairPromptVersion));
        foreach (var repair in spans.Skip(1))
        {
            Assert.Equal("repair-001", repair.GetTagItem(LlmTelemetry.RepairPromptVersion));
            Assert.Equal("extract-003", repair.GetTagItem(LlmTelemetry.PromptVersion));
        }

        AssertCallLabelsMatchAttempts(json, spans);
    }

    [Fact]
    public async Task A_prompt_version_override_labels_every_span_with_the_selected_prompt()
    {
        var wrong = ValidInvoiceJson(invoice => invoice["totals"]!["invoice_total"] = "156.00");
        var gateway = new ScriptedGateway(_ => Task.FromResult(Response(wrong, model: "claude-haiku-4-5")));
        var exported = new ExportedActivities();
        await using var host = await StartAsync(exported, gateway);

        var body = Body(mutate: o => o["overrides"] = new JsonObject { ["prompt_version"] = "extract-002" });
        var json = await ReadJsonAsync(await host.PostAsync(body, Key));
        var traceId = (string)json["trace_id"]!;

        Assert.Equal("extract-002", (string?)json["effective"]!["prompt_version"]);
        var spans = ModelCalls(exported, traceId);
        Assert.Equal(3, spans.Length);
        Assert.All(spans, s => Assert.Equal("extract-002", s.GetTagItem(LlmTelemetry.PromptVersion)));
        Assert.Null(spans[0].GetTagItem(LlmTelemetry.RepairPromptVersion));
        Assert.Equal("repair-001", spans[1].GetTagItem(LlmTelemetry.RepairPromptVersion));
        Assert.Equal("repair-001", spans[2].GetTagItem(LlmTelemetry.RepairPromptVersion));
        AssertCallLabelsMatchAttempts(json, spans);
    }

    private static void AssertCallLabelsMatchAttempts(JsonNode json, Activity[] spans)
    {
        var attempts = json["attempts"]!.AsArray();
        Assert.Equal(attempts.Count, spans.Length);
        for (var i = 0; i < spans.Length; i++)
        {
            Assert.Equal((string?)attempts[i]!["prompt_version"], CallLabel(spans[i]));
        }
    }

    // Reproduces the extractor's attempt label: the initial attempt names the extraction prompt, a repair attempt the repair prompt.
    private static string? CallLabel(Activity span) =>
        (span.GetTagItem(LlmTelemetry.RepairPromptVersion) ?? span.GetTagItem(LlmTelemetry.PromptVersion)) as string;

    [Fact]
    public async Task An_inbound_sampled_traceparent_is_continued_by_the_chat_span()
    {
        var exported = new ExportedActivities();
        await using var host = await StartAsync(exported, HaikuGateway());

        var json = await ReadJsonAsync(await host.PostAsync(Body(), Key, Sampled));

        Assert.Equal(InboundTraceId, (string?)json["trace_id"]);
        Assert.Single(ModelCalls(exported, InboundTraceId));
    }

    [Fact]
    public async Task An_inbound_unsampled_traceparent_still_exports_the_chat_span_on_the_inbound_trace_id()
    {
        var exported = new ExportedActivities();
        await using var host = await StartAsync(exported, HaikuGateway());

        var json = await ReadJsonAsync(await host.PostAsync(Body(), Key, Unsampled));

        Assert.Equal(InboundTraceId, (string?)json["trace_id"]);
        Assert.Single(ModelCalls(exported, InboundTraceId));
    }

    [Fact]
    public async Task A_configured_ratio_zero_sampler_does_not_drop_the_chat_span()
    {
        var config = NoExporter();
        config["OTEL_TRACES_SAMPLER"] = "traceidratio";
        config["OTEL_TRACES_SAMPLER_ARG"] = "0";
        var exported = new ExportedActivities();
        await using var host = await StartAsync(exported, HaikuGateway(), config);

        var json = await ReadJsonAsync(await host.PostAsync(Body(), Key));

        Assert.Single(ModelCalls(exported, (string)json["trace_id"]!));
    }

    [Fact]
    public async Task The_host_logs_that_no_exporter_is_registered_when_neither_variable_is_set()
    {
        var exported = new ExportedActivities();
        await using var host = await StartAsync(exported, HaikuGateway());

        Assert.Contains(
            host.Logs.Messages,
            m => m.Contains("tracing: no exporter (OTEL_EXPORTER_OTLP_TRACES_ENDPOINT and OTEL_EXPORTER_OTLP_ENDPOINT unset)"));
    }

    [Fact]
    public async Task The_host_logs_the_traces_variable_when_only_it_is_set()
    {
        var exported = new ExportedActivities();
        await using var host = await StartAsync(exported, HaikuGateway(), Endpoints(traces: "http://127.0.0.1:1"));

        Assert.Contains(
            host.Logs.Messages,
            m => m.Contains("tracing: OTLP export to http://127.0.0.1:1 (from OTEL_EXPORTER_OTLP_TRACES_ENDPOINT)"));
    }

    [Fact]
    public async Task The_host_logs_the_generic_variable_when_only_it_is_set()
    {
        var exported = new ExportedActivities();
        await using var host = await StartAsync(exported, HaikuGateway(), Endpoints(generic: "http://127.0.0.1:2"));

        Assert.Contains(
            host.Logs.Messages,
            m => m.Contains("tracing: OTLP export to http://127.0.0.1:2 (from OTEL_EXPORTER_OTLP_ENDPOINT)"));
    }

    [Fact]
    public async Task The_host_logs_the_traces_variable_when_both_are_set()
    {
        var exported = new ExportedActivities();
        var config = Endpoints(traces: "http://127.0.0.1:1", generic: "http://127.0.0.1:2");
        await using var host = await StartAsync(exported, HaikuGateway(), config);

        var line = Assert.Single(host.Logs.Messages, m => m.Contains("tracing:"));
        Assert.EndsWith("tracing: OTLP export to http://127.0.0.1:1 (from OTEL_EXPORTER_OTLP_TRACES_ENDPOINT)", line.TrimEnd());
    }

    [Fact]
    public async Task A_whitespace_traces_variable_counts_as_unset_and_the_generic_one_wins()
    {
        var exported = new ExportedActivities();
        await using var host = await StartAsync(exported, HaikuGateway(), Endpoints(traces: "  ", generic: "http://127.0.0.1:2"));

        Assert.Contains(
            host.Logs.Messages,
            m => m.Contains("tracing: OTLP export to http://127.0.0.1:2 (from OTEL_EXPORTER_OTLP_ENDPOINT)"));
    }

    [Fact]
    public async Task The_startup_line_shows_scheme_host_and_port_only()
    {
        var exported = new ExportedActivities();
        var config = Endpoints(traces: "https://user:pass@collector.example:4318/v1/traces?token=abc");
        await using var host = await StartAsync(exported, HaikuGateway(), config);

        var line = Assert.Single(host.Logs.Messages, m => m.Contains("tracing:"));
        Assert.EndsWith("tracing: OTLP export to https://collector.example:4318 (from OTEL_EXPORTER_OTLP_TRACES_ENDPOINT)", line.TrimEnd());
        Assert.DoesNotContain("user", line);
        Assert.DoesNotContain("pass", line);
        Assert.DoesNotContain("/v1/traces", line);
        Assert.DoesNotContain("token", line);
    }

    [Fact]
    public async Task The_startup_line_keeps_the_brackets_of_an_ipv6_host()
    {
        var exported = new ExportedActivities();
        await using var host = await StartAsync(exported, HaikuGateway(), Endpoints(generic: "http://[::1]:4317"));

        Assert.Contains(
            host.Logs.Messages,
            m => m.Contains("tracing: OTLP export to http://[::1]:4317 (from OTEL_EXPORTER_OTLP_ENDPOINT)"));
    }

    [Theory]
    [InlineData(TracesVariable, "jaeger:4317")]
    [InlineData(TracesVariable, "not a url")]
    [InlineData(GenericVariable, "jaeger:4317")]
    [InlineData(GenericVariable, "not a url")]
    [InlineData(GenericVariable, "ftp://collector.example:21")]
    public async Task A_malformed_endpoint_stops_startup_naming_the_variable_and_not_the_value(string variable, string value)
    {
        var config = NoExporter();
        config[variable] = value;

        var error = await Assert.ThrowsAsync<InvalidOperationException>(
            () => StartAsync(new ExportedActivities(), HaikuGateway(), config));

        Assert.Equal($"{variable} must be an absolute http or https URL.", error.Message);
        Assert.DoesNotContain(value, error.Message);
    }

    [Fact]
    public async Task A_malformed_generic_value_stops_startup_even_behind_a_valid_traces_value()
    {
        var config = Endpoints(traces: "http://127.0.0.1:1", generic: "jaeger:4317");

        var error = await Assert.ThrowsAsync<InvalidOperationException>(
            () => StartAsync(new ExportedActivities(), HaikuGateway(), config));

        Assert.Contains(GenericVariable, error.Message);
        Assert.DoesNotContain("jaeger", error.Message);
    }

    [Fact]
    public async Task With_both_variables_the_spans_reach_the_traces_receiver_and_not_the_generic_one()
    {
        using var tracesReceiver = new LoopbackReceiver();
        using var genericReceiver = new LoopbackReceiver();
        var config = Endpoints(traces: $"{tracesReceiver.BaseUrl}traces", generic: genericReceiver.BaseUrl.TrimEnd('/'));
        config["OTEL_EXPORTER_OTLP_PROTOCOL"] = "http/protobuf";
        var exported = new ExportedActivities();
        await using var host = await StartAsync(exported, HaikuGateway(), config);

        Assert.Equal(HttpStatusCode.OK, (await host.PostAsync(Body(), Key)).StatusCode);
        Assert.True(host.App.Services.GetRequiredService<TracerProvider>().ForceFlush(10_000));

        var posts = tracesReceiver.Posts;
        Assert.NotEmpty(posts);
        Assert.All(posts, path => Assert.Equal("/traces", path));
        Assert.Empty(genericReceiver.Posts);
        Assert.Contains(
            host.Logs.Messages,
            m => m.Contains($"tracing: OTLP export to {tracesReceiver.BaseUrl.TrimEnd('/')} (from OTEL_EXPORTER_OTLP_TRACES_ENDPOINT)"));
    }

    [Fact]
    public async Task With_only_the_generic_variable_the_spans_land_on_its_traces_path()
    {
        using var tracesReceiver = new LoopbackReceiver();
        using var genericReceiver = new LoopbackReceiver();
        var config = Endpoints(generic: genericReceiver.BaseUrl.TrimEnd('/'));
        config["OTEL_EXPORTER_OTLP_PROTOCOL"] = "http/protobuf";
        var exported = new ExportedActivities();
        await using var host = await StartAsync(exported, HaikuGateway(), config);

        Assert.Equal(HttpStatusCode.OK, (await host.PostAsync(Body(), Key)).StatusCode);
        Assert.True(host.App.Services.GetRequiredService<TracerProvider>().ForceFlush(10_000));

        var posts = genericReceiver.Posts;
        Assert.NotEmpty(posts);
        Assert.All(posts, path => Assert.Equal("/v1/traces", path));
        Assert.Empty(tracesReceiver.Posts);
        Assert.Contains(
            host.Logs.Messages,
            m => m.Contains($"tracing: OTLP export to {genericReceiver.BaseUrl.TrimEnd('/')} (from OTEL_EXPORTER_OTLP_ENDPOINT)"));
    }

    /// <summary>
    /// An OTLP receiver on a free loopback port: answers 200 with an empty body and records the path of every POST.
    /// </summary>
    private sealed class LoopbackReceiver : IDisposable
    {
        private readonly HttpListener listener = new();
        private readonly List<string> posts = [];

        public LoopbackReceiver()
        {
            var probe = new TcpListener(IPAddress.Loopback, 0);
            probe.Start();
            var port = ((IPEndPoint)probe.LocalEndpoint).Port;
            probe.Stop();

            BaseUrl = $"http://127.0.0.1:{port}/";
            listener.Prefixes.Add(BaseUrl);
            listener.Start();
            _ = Task.Run(AcceptLoopAsync);
        }

        /// <summary>The listener's prefix, with a trailing slash.</summary>
        public string BaseUrl { get; }

        public string[] Posts
        {
            get
            {
                lock (posts)
                {
                    return [.. posts];
                }
            }
        }

        public void Dispose() => listener.Close();

        private async Task AcceptLoopAsync()
        {
            while (listener.IsListening)
            {
                HttpListenerContext context;
                try
                {
                    context = await listener.GetContextAsync();
                }
                catch (Exception ex) when (ex is HttpListenerException or ObjectDisposedException or InvalidOperationException)
                {
                    return;
                }

                if (context.Request.HttpMethod == "POST")
                {
                    lock (posts)
                    {
                        posts.Add(context.Request.Url!.AbsolutePath);
                    }
                }

                context.Response.StatusCode = 200;
                context.Response.ContentLength64 = 0;
                context.Response.Close();
            }
        }
    }

    /// <summary>A lock-protected collection for the in-memory exporter, which adds from the thread that ends a span.</summary>
    private sealed class ExportedActivities : ICollection<Activity>
    {
        private readonly List<Activity> items = [];

        public int Count
        {
            get
            {
                lock (items)
                {
                    return items.Count;
                }
            }
        }

        public bool IsReadOnly => false;

        public Activity[] Snapshot()
        {
            lock (items)
            {
                return [.. items];
            }
        }

        public void Add(Activity item)
        {
            lock (items)
            {
                items.Add(item);
            }
        }

        public void Clear()
        {
            lock (items)
            {
                items.Clear();
            }
        }

        public bool Contains(Activity item)
        {
            lock (items)
            {
                return items.Contains(item);
            }
        }

        public void CopyTo(Activity[] array, int arrayIndex)
        {
            lock (items)
            {
                items.CopyTo(array, arrayIndex);
            }
        }

        public bool Remove(Activity item)
        {
            lock (items)
            {
                return items.Remove(item);
            }
        }

        public IEnumerator<Activity> GetEnumerator() => ((IEnumerable<Activity>)Snapshot()).GetEnumerator();

        IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
    }
}
