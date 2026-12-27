"""Create or reproof a local extended family without changing existing sources."""

from pathlib import Path

from font_forge import Workspace


def main():
    with Workspace(Path.cwd()) as workspace:
        project = "mythic-uncial"
        if not (workspace.root / "projects" / project).exists():
            workspace.init(project, extended=True)
        snapshot = workspace.inspect_project(project)
        sample = "HERO STONE   North Star   AV   café   piñata   déjà vu   0123456789"
        if set(sample) - set(snapshot.coverage):
            sample = "HERO STONE"
        for style in snapshot.styles:
            build = workspace.build_font(project, style, snapshot.revision)
            report = workspace.validate_font(build.build_id)
            proof = workspace.render_specimen(build.build_id, sample)
            print(style, len(report.coverage), "characters")
            print((workspace.root / build.manifest).with_name("font.ttf"))
            print(workspace.root / proof.location)


if __name__ == "__main__":
    main()
