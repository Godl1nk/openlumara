// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 19:30 +08:00 harness:Claude
// Pi reads AGENTS.md from every parent folder. Workspaces live inside OpenLumara's own folder,
// so drop the files found above the workspace root; a project's own files stay.
import { dirname, sep } from "node:path";

export default function projectContext(pi: any) {
	const workspaceRoot = process.env.PI_CODER_WORKSPACE_ROOT;
	if (!workspaceRoot) return;
	const isAboveRoot = (file: { path: string }) => {
		const folder = dirname(file.path);
		return folder !== workspaceRoot && workspaceRoot.startsWith(folder.endsWith(sep) ? folder : folder + sep);
	};
	pi.on("before_agent_start", (event: any) => {
		const options = event.systemPromptOptions;
		if (options?.contextFiles) options.contextFiles = options.contextFiles.filter((file: any) => !isAboveRoot(file));
	});
}
