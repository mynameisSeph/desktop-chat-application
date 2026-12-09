using System.IO;
using System.Net.Http;
using System.Net.Http.Json;
using System.Runtime.CompilerServices;
using System.Text.Json;
namespace LocalRag.App;

public class RagApiClient
{
    private readonly HttpClient _http = new()
    { BaseAddress = new Uri("http://127.0.0.1:8000/"), Timeout = TimeSpan.FromMinutes(30) };

    public async Task<List<string>> DocumentsAsync() =>
        await _http.GetFromJsonAsync<List<string>>("documents") ?? new();

    public async Task UploadAsync(string path)
    {
        using var form = new MultipartFormDataContent();
        form.Add(new StreamContent(File.OpenRead(path)), "file", Path.GetFileName(path));
        using var res = await _http.PostAsync("documents", form);
        res.EnsureSuccessStatusCode();
    }

    public IAsyncEnumerable<string> AskAsync(string question, CancellationToken ct = default) =>
        StreamAsync("chat", new { question }, null, ct);

    public IAsyncEnumerable<string> SummarizeAsync(string file, Action<string> onStatus, CancellationToken ct = default) =>
        StreamAsync("summarize", new { file }, onStatus, ct);

    public IAsyncEnumerable<string> CriticalQuestionsAsync(string file, Action<string> onStatus, CancellationToken ct = default) =>
        StreamAsync("critical-questions", new { file, count = 5 }, onStatus, ct);

    private async IAsyncEnumerable<string> StreamAsync(
        string path, object body, Action<string>? onStatus,
        [EnumeratorCancellation] CancellationToken ct = default)
    {
        using var req = new HttpRequestMessage(HttpMethod.Post, path) { Content = JsonContent.Create(body) };
        using var res = await _http.SendAsync(req, HttpCompletionOption.ResponseHeadersRead, ct);
        res.EnsureSuccessStatusCode();
        using var reader = new StreamReader(await res.Content.ReadAsStreamAsync(ct));
        while (await reader.ReadLineAsync(ct) is { } line)
        {
            using var json = JsonDocument.Parse(line);
            if (json.RootElement.TryGetProperty("status", out var status))
                onStatus?.Invoke(status.GetString()!);
            else
                yield return json.RootElement.GetProperty("token").GetString()!;
        }
    }
}
