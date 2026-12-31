import Foundation

struct CheckItem: Decodable {
    let state: String
    let title: String
    let detail: String
}

private struct Report: Decodable {
    let checks: [CheckItem]
}

private struct LocalConfig: Decodable {
    let python: String
    let workspace: String
    let backupRoot: String
    let provider: String
    let port: Int

    static func load() -> LocalConfig? {
        guard let url = Bundle.main.url(forResource: "LocalConfig", withExtension: "json"),
              let data = try? Data(contentsOf: url),
              let config = try? JSONDecoder().decode(LocalConfig.self, from: data),
              [config.python, config.workspace, config.backupRoot].allSatisfy({ $0.hasPrefix("/") }),
              (1...65535).contains(config.port), !config.provider.isEmpty else { return nil }
        return config
    }
}

func backupFolder() -> URL? {
    LocalConfig.load().map { URL(fileURLWithPath: $0.backupRoot, isDirectory: true) }
}

// Called on a background queue. The checker's JSON is the only output shown in the UI.
func runChecks() -> [CheckItem] {
    func failure(_ detail: String) -> [CheckItem] {
        [CheckItem(state: "fail", title: "未能完成检查", detail: detail)]
    }

    guard let config = LocalConfig.load(),
          let script = Bundle.main.url(forResource: "router", withExtension: "py") else {
        return failure("缺少有效的本机配置或检查脚本，请重新构建应用。")
    }
    let process = Process()
    process.executableURL = URL(fileURLWithPath: config.python)
    process.arguments = [
        "-I", "-B", script.path, "check",
        "--workspace", config.workspace, "--backup-root", config.backupRoot,
        "--provider", config.provider, "--port", String(config.port), "--json"
    ]
    process.currentDirectoryURL = script.deletingLastPathComponent()
    process.standardInput = FileHandle.nullDevice
    process.standardError = FileHandle.nullDevice
    let output = Pipe()
    process.standardOutput = output
    do {
        try process.run()
    } catch {
        return failure("无法启动构建时使用的 Python 3。请确认它仍可用，或重新构建应用。")
    }
    DispatchQueue.global(qos: .utility).asyncAfter(deadline: .now() + 60) { [weak process] in
        if let task = process, task.isRunning { task.terminate() }
    }
    // Drain the pipe before waiting. An unhealthy environment may still produce
    // a complete report with a nonzero exit status.
    let data = output.fileHandleForReading.readDataToEndOfFile()
    process.waitUntilExit()
    guard let report = try? JSONDecoder().decode(Report.self, from: data),
          !report.checks.isEmpty,
          report.checks.allSatisfy({ ["ok", "warn", "fail", "info"].contains($0.state) }) else {
        return failure("检查超时或没有返回有效报告。请重试，或在终端运行检查脚本查看结果。")
    }
    return report.checks
}
