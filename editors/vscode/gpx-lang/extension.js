const vscode = require('vscode');

function activate(context) {
    // 1. Register Debug Configuration Provider for GPX
    context.subscriptions.push(vscode.debug.registerDebugConfigurationProvider('gpx', {
        provideDebugConfigurations(folder, token) {
            return [
                {
                    name: 'GPX: Run & Debug Current File',
                    type: 'gpx',
                    request: 'launch',
                    program: '${file}',
                    stopOnEntry: true
                }
            ];
        },
        resolveDebugConfiguration(folder, config, token) {
            if (!config.type && !config.request && !config.name) {
                const editor = vscode.window.activeTextEditor;
                if (editor && editor.document.languageId === 'gpx') {
                    config.type = 'gpx';
                    config.name = 'GPX: Run & Debug Current File';
                    config.request = 'launch';
                    config.program = '${file}';
                    config.stopOnEntry = true;
                }
            }
            if (!config.program) {
                config.program = '${file}';
            }
            return config;
        }
    }));

    // 2. Register Debug Adapter Descriptor Factory (Connects to GPX DAP Server)
    context.subscriptions.push(vscode.debug.registerDebugAdapterDescriptorFactory('gpx', {
        createDebugAdapterDescriptor(session, executable) {
            const cwd = vscode.workspace.workspaceFolders ? vscode.workspace.workspaceFolders[0].uri.fsPath : undefined;
            return new vscode.DebugAdapterExecutable('python', ['-m', 'compiler.dap'], {
                cwd: cwd
            });
        }
    }));

    // 3. Register Editor Commands (Run, Debug, Terminal Stepper)
    context.subscriptions.push(vscode.commands.registerCommand('gpx.debug', () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('No active GPX file to debug.');
            return;
        }
        vscode.debug.startDebugging(undefined, {
            name: 'GPX: Debug Current File',
            type: 'gpx',
            request: 'launch',
            program: editor.document.fileName,
            stopOnEntry: true
        });
    }));

    context.subscriptions.push(vscode.commands.registerCommand('gpx.run', () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('No active GPX file to run.');
            return;
        }
        const terminal = vscode.window.createTerminal('GPX Output');
        terminal.show();
        terminal.sendText(`gpx "${editor.document.fileName}" --run`);
    }));

    context.subscriptions.push(vscode.commands.registerCommand('gpx.terminalStep', () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('No active GPX file to step.');
            return;
        }
        const terminal = vscode.window.createTerminal('GPX Inspector');
        terminal.show();
        terminal.sendText(`gpx "${editor.document.fileName}" --step`);
    }));
}

function deactivate() {}

module.exports = { activate, deactivate };
