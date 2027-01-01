# From WSL to a browser of Windows: joins its debugging socket to stdin and stdout, one message a line. It reads and keeps nothing itself.
param([Parameter(Mandatory = $true)][string]$PortFile)
$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @'
using System; using System.IO; using System.Net.WebSockets; using System.Text; using System.Threading;
public static class ForgeBridge {
  public static void Run(string url) {
    var socket = new ClientWebSocket(); var never = CancellationToken.None; var utf8 = new UTF8Encoding(false);
    socket.ConnectAsync(new Uri(url), never).Wait();
    var output = Console.OpenStandardOutput(); var hello = utf8.GetBytes("{\"joined\":true}\n"); output.Write(hello, 0, hello.Length); output.Flush();
    var ears = new Thread(() => { var piece = new byte[1 << 20]; try { for (;;) { var whole = new MemoryStream(); WebSocketReceiveResult got;
      do { got = socket.ReceiveAsync(new ArraySegment<byte>(piece), never).Result; if (got.MessageType == WebSocketMessageType.Close) Environment.Exit(0); whole.Write(piece, 0, got.Count); } while (!got.EndOfMessage);
      whole.WriteByte(10); whole.WriteTo(output); output.Flush(); } } catch { Environment.Exit(1); } });
    ears.IsBackground = true; ears.Start();
    var input = new StreamReader(Console.OpenStandardInput(), utf8); string line;
    while ((line = input.ReadLine()) != null) if (line.Length > 0) socket.SendAsync(new ArraySegment<byte>(utf8.GetBytes(line)), WebSocketMessageType.Text, true, never).Wait();
  }
}
'@
$told = @(Get-Content -LiteralPath $PortFile)
[ForgeBridge]::Run("ws://127.0.0.1:$([int]$told[0])$($told[1])")
