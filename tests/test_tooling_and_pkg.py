"""
Comprehensive Test Suite for GPX Developer Tooling:
1. Package Manager (compiler/pkg.py): init, new, add, remove, list, install, build, run, test, pack
2. Code Formatter (compiler/fmt.py): canonical indentation, operator spacing, idempotence
3. Linter & Diagnostics (compiler/lint.py): unused variables, naming conventions, unreachable code
4. Offline Documentation Engine (compiler/doc_engine.py): catalog search & HTML portal generation
"""

import unittest
import shutil
import tempfile
from pathlib import Path
from compiler.pkg import PackageManager, GPXProjectManifest
from compiler.fmt import GPXFormatter
from compiler.lint import GPXLinter
from compiler.doc_engine import GPXDocEngine, DOC_CATALOG


class TestDeveloperToolingAndPkg(unittest.TestCase):
    def setUp(self):
        self.test_dir = Path(tempfile.mkdtemp(prefix="gpx_test_tooling_"))

    def tearDown(self):
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir, ignore_errors=True)

    # =========================================================================
    # 1. Package Manager (gpx pkg)
    # =========================================================================

    def test_package_init_and_templates(self):
        proj_dir = self.test_dir / "my_cli_app"
        manifest = PackageManager.init(proj_dir, name="my_cli_app", template="cli")
        self.assertTrue((proj_dir / "gpx.toml").exists())
        self.assertTrue((proj_dir / "src" / "main.gpx").exists())
        self.assertTrue((proj_dir / "tests" / "test_main.gpx").exists())
        self.assertTrue((proj_dir / "README.md").exists())
        self.assertEqual(manifest.name, "my_cli_app")
        self.assertEqual(manifest.target, "c")

    def test_package_new_lib_template(self):
        proj_dir = PackageManager.new("my_math_lib", template="lib", parent_dir=self.test_dir)
        self.assertTrue(proj_dir.exists())
        manifest = GPXProjectManifest.load(proj_dir)
        self.assertEqual(manifest.name, "my_math_lib")
        content = (proj_dir / "src" / "main.gpx").read_text(encoding="utf-8")
        self.assertIn("struct Calculator", content)

    def test_package_add_and_remove_dependency(self):
        proj_dir = self.test_dir / "dep_app"
        PackageManager.init(proj_dir, name="dep_app")

        # Add dependency
        PackageManager.add(proj_dir, "json_helper", version="1.2.0")
        manifest = GPXProjectManifest.load(proj_dir)
        self.assertIn("json_helper", manifest.dependencies)
        self.assertEqual(manifest.dependencies["json_helper"], "1.2.0")

        # Add path dependency
        PackageManager.add(proj_dir, "local_lib", path="../local_lib")
        manifest = GPXProjectManifest.load(proj_dir)
        self.assertEqual(manifest.dependencies["local_lib"], {"path": "../local_lib"})

        # Remove dependency
        PackageManager.remove(proj_dir, "json_helper")
        manifest = GPXProjectManifest.load(proj_dir)
        self.assertNotIn("json_helper", manifest.dependencies)
        self.assertIn("local_lib", manifest.dependencies)

    def test_package_pack_archive(self):
        proj_dir = self.test_dir / "pack_app"
        PackageManager.init(proj_dir, name="pack_app")
        pkg_tar = PackageManager.pack(proj_dir)
        self.assertTrue(pkg_tar.exists())
        self.assertTrue(pkg_tar.stat().st_size > 0)
        self.assertTrue(pkg_tar.name.endswith(".gpxpkg"))

    def test_package_build_and_run(self):
        proj_dir = self.test_dir / "build_app"
        PackageManager.init(proj_dir, name="build_app", template="cli")
        res_test = PackageManager.test(proj_dir)
        self.assertEqual(res_test, 0)

    # =========================================================================
    # 2. Code Formatter (gpx fmt)
    # =========================================================================

    def test_formatter_spacing_and_indentation(self):
        unformatted = """
fn calc(x:int,y:int)->int{
let z=x+y;
if z==10{
return z*2;
}
return z;
}
"""
        expected_snippets = [
            "fn calc(x: int, y: int) -> int {",
            "    let z = x + y;",
            "    if z == 10 {",
            "        return z * 2;",
            "    }",
            "    return z;",
            "}"
        ]
        formatted = GPXFormatter.format_source(unformatted)
        for snippet in expected_snippets:
            self.assertIn(snippet, formatted)

    def test_formatter_idempotence(self):
        sample = """
fn (self: *Vector) add(other: Vector) -> Vector {
    let res: Vector;
    res.x = self.x + other.x;
    res.y = self.y + other.y;
    return res;
}
"""
        pass1 = GPXFormatter.format_source(sample)
        pass2 = GPXFormatter.format_source(pass1)
        self.assertEqual(pass1, pass2)

    # =========================================================================
    # 3. Linter & Static Analysis (gpx lint)
    # =========================================================================

    def test_linter_detects_unused_variable(self):
        code = """
        fn test_unused(): int {
            let active = 1;
            let unused_counter = 42;
            return active;
        }
        """
        linter = GPXLinter()
        diags = linter.lint_source(code)
        codes = [d.code for d in diags]
        self.assertIn("GPX-W301", codes)
        diag = next(d for d in diags if d.code == "GPX-W301")
        self.assertIn("unused_counter", diag.message)

    def test_linter_detects_unreachable_code(self):
        code = """
        fn unreachable_check(): int {
            return 10;
            let dead_code = 20;
        }
        """
        linter = GPXLinter()
        diags = linter.lint_source(code)
        codes = [d.code for d in diags]
        self.assertIn("GPX-W201", codes)

    def test_linter_style_naming_convention(self):
        code = """
        struct bad_struct_name {
            id: int
        }
        fn BadFunctionName(): int {
            return 0;
        }
        """
        linter = GPXLinter()
        diags = linter.lint_source(code)
        codes = [d.code for d in diags]
        self.assertIn("GPX-W103", codes)  # Struct should be PascalCase

    # =========================================================================
    # 4. Offline Documentation Engine (gpx doc)
    # =========================================================================

    def test_doc_engine_catalog_completeness(self):
        libs = DOC_CATALOG["libraries"]
        self.assertIn("<io.gpx>", libs)
        self.assertIn("<fs.gpx>", libs)
        self.assertIn("<datetime.gpx>", libs)
        self.assertIn("<json.gpx>", libs)
        self.assertIn("<string.gpx>", libs)
        self.assertIn("<math.gpx>", libs)
        self.assertIn("<memory.gpx>", libs)

    def test_doc_engine_html_bundle_generation(self):
        out_docs = self.test_dir / "docs_export"
        index_file = GPXDocEngine.generate_html_bundle(out_docs)
        self.assertTrue(index_file.exists())
        html = index_file.read_text(encoding="utf-8")
        self.assertIn("<title>GPX Language Reference & Offline Documentation</title>", html)
        self.assertIn("const catalog =", html)
        self.assertIn("<datetime.gpx>", html)
        self.assertIn("<json.gpx>", html)
        self.assertIn("<fs.gpx>", html)


if __name__ == "__main__":
    unittest.main()
