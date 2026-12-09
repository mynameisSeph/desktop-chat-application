using System.Windows;
using System.Windows.Controls;
using Microsoft.Win32;
namespace LocalRag.App;

public partial class MainWindow : Window
{
    private readonly RagApiClient _api = new();
    public MainWindow() => InitializeComponent();

    private async void OnLoaded(object sender, RoutedEventArgs e) => await Run(() => RefreshDocs());

    private async Task RefreshDocs(string? select = null)
    {
        var current = select ?? DocBox.SelectedItem as string;
        DocBox.ItemsSource = await _api.DocumentsAsync();
        DocBox.SelectedItem = current;
        if (DocBox.SelectedItem is null && DocBox.Items.Count > 0) DocBox.SelectedIndex = 0;
    }

    private async void AddPdf(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFileDialog { Filter = "PDF|*.pdf" };
        if (dialog.ShowDialog() != true) return;
        await Run(async () =>
        {
            Status.Text = "กำลังอ่านเอกสาร...";
            await _api.UploadAsync(dialog.FileName);
            await RefreshDocs(System.IO.Path.GetFileName(dialog.FileName));
            Status.Text = "เพิ่มเอกสารแล้ว";
        });
    }

    private async void Ask(object sender, RoutedEventArgs e)
    {
        var question = Input.Text.Trim();
        if (question.Length == 0) return;
        await Run(async () =>
        {
            Output.Clear();
            Status.Text = "กำลังค้นหาคำตอบ...";
            await foreach (var token in _api.AskAsync(question)) Output.AppendText(token);
            Status.Text = "";
        });
    }

    private async void Summarize(object sender, RoutedEventArgs e) =>
        await StreamForDoc((file, onStatus) => _api.SummarizeAsync(file, onStatus));

    private async void CriticalQuestions(object sender, RoutedEventArgs e) =>
        await StreamForDoc((file, onStatus) => _api.CriticalQuestionsAsync(file, onStatus));

    private async Task StreamForDoc(Func<string, Action<string>, IAsyncEnumerable<string>> source)
    {
        if (DocBox.SelectedItem is not string file) { Status.Text = "เลือกเอกสารก่อน"; return; }
        await Run(async () =>
        {
            Output.Clear();
            Status.Text = "กำลังเริ่ม...";
            await foreach (var token in source(file, s => Status.Text = s)) Output.AppendText(token);
            Status.Text = "";
        });
    }

    private async Task Run(Func<Task> action)
    {
        var buttons = new Button[] { AddButton, AskButton, SummaryButton, QuestionsButton };
        foreach (var b in buttons) b.IsEnabled = false;
        try { await action(); }
        catch (Exception ex) { Status.Text = "ทำงานไม่สำเร็จ: " + ex.Message; }
        finally { foreach (var b in buttons) b.IsEnabled = true; }
    }
}
