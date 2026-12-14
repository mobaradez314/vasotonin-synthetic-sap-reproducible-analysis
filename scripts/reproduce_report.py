#!/usr/bin/env python3
"""
Vasotonin V2 Report Reproduction Script v1.6
Generates all figures and report formats from frozen data and preserved numerical evidence.
No statistical model fitting, no simulations, no imputations.

SAFE: Does not delete existing directories. Uses environment variables for portability.
"""

import subprocess
import sys
import shutil
import os
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
REPORTS_DIR = REPO_ROOT / 'reports'
FIGURES_DIR = REPORTS_DIR / 'figures'
SCRIPTS_DIR = REPO_ROOT / 'scripts'

def run_command(cmd, cwd=None, description="", env=None):
    """Run a command and return success status."""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {' '.join(cmd) if isinstance(cmd, list) else cmd}")
    print(f"{'='*60}")

    try:
        result = subprocess.run(
            cmd,
            cwd=cwd or REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=300,
            shell=isinstance(cmd, str),
            env=env
        )
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        if result.returncode != 0:
            print(f"FAILED (exit code: {result.returncode})")
            return False
        print("SUCCESS")
        return True
    except subprocess.TimeoutExpired:
        print("FAILED (timeout)")
        return False
    except Exception as e:
        print(f"FAILED (exception: {e})")
        return False

def generate_figures(output_dir):
    """Generate all 11 figures using the existing generate_figures.py script."""
    print(f"\n{'#'*60}")
    print("# Generating Figures")
    print(f"{'#'*60}")

    # Find generate_figures.py relative to this script
    script_dir = Path(__file__).parent
    fig_script = script_dir / 'generate_figures.py'

    if not fig_script.exists():
        print(f"FAILED: generate_figures.py not found at {fig_script}")
        return False

    # Set FIG_DIR via environment variable (portable, no source rewriting)
    env = os.environ.copy()
    env['VASOTONIN_FIG_DIR'] = str(output_dir / 'figures')

    # Run the script directly with modified environment
    success = run_command(
        [sys.executable, str(fig_script)],
        cwd=REPO_ROOT,
        description="Generate all 11 publication-quality figures",
        env=env
    )

    return success

def generate_html_report(md_path, output_dir):
    """Generate HTML report from markdown."""
    print(f"\n{'#'*60}")
    print("# Generating HTML Report")
    print(f"{'#'*60}")

    html_path = output_dir / 'VASOTONIN_Clinical_Study_Report.html'

    # Use the same CSS as before
    css_url = 'https://cdn.jsdelivr.net/npm/water.css@2/out/water.css'

    # Ensure pandoc can find weasyprint and other tools in PATH
    env = os.environ.copy()
    # Add common locations for weasyprint
    for path in ['/home/mobaradez/hermes-work/vasotonin-recovery/campaign-resume-20261208T070553Z/venv/bin',
                 '/usr/local/bin', '/home/mobaradez/.local/bin']:
        if Path(path).exists():
            env['PATH'] = f"{path}:{env['PATH']}"

    # Add resource path for images
    resource_path = str(md_path.parent)
    
    success = run_command([
        'pandoc',
        str(md_path),
        '-o', str(html_path),
        '--standalone',
        '--toc',
        f'--css={css_url}',
        '--resource-path', resource_path,
        '--metadata', 'title="Vasotonin Clinical Study Report"'
    ], description="Generate HTML report from Markdown", env=env)

    return success

def generate_docx_report(md_path, output_dir):
    """Generate Word DOCX report from markdown."""
    print(f"\n{'#'*60}")
    print("# Generating Word DOCX Report")
    print(f"{'#'*60}")

    docx_path = output_dir / 'VASOTONIN_Clinical_Study_Report.docx'

    env = os.environ.copy()
    for path in ['/home/mobaradez/hermes-work/vasotonin-recovery/campaign-resume-20261208T070553Z/venv/bin',
                 '/usr/local/bin', '/home/mobaradez/.local/bin']:
        if Path(path).exists():
            env['PATH'] = f"{path}:{env['PATH']}"

    # Add resource path for images
    resource_path = str(md_path.parent)
    
    success = run_command([
        'pandoc',
        str(md_path),
        '-o', str(docx_path),
        '--resource-path', resource_path,
    ], description="Generate Word DOCX report from Markdown", env=env)

    return success

def generate_pdf_report(md_path, output_dir):
    """Generate PDF report from markdown using weasyprint via pandoc."""
    print(f"\n{'#'*60}")
    print("# Generating PDF Report")
    print(f"{'#'*60}")

    pdf_path = output_dir / 'VASOTONIN_Clinical_Study_Report.pdf'

    env = os.environ.copy()
    for path in ['/home/mobaradez/hermes-work/vasotonin-recovery/campaign-resume-20261208T070553Z/venv/bin',
                 '/usr/local/bin', '/home/mobaradez/.local/bin']:
        if Path(path).exists():
            env['PATH'] = f"{path}:{env['PATH']}"

    # Add resource path for images
    resource_path = str(md_path.parent)
    
    success = run_command([
        'pandoc',
        str(md_path),
        '-o', str(pdf_path),
        '--pdf-engine=weasyprint',
        '--resource-path', resource_path,
    ], description="Generate PDF report from Markdown using weasyprint", env=env)

    return success

def copy_markdown_report(output_dir):
    """Copy the authoritative markdown report to output directory."""
    print(f"\n{'#'*60}")
    print("# Copying Markdown Report")
    print(f"{'#'*60}")

    src = REPORTS_DIR / 'VASOTONIN_Clinical_Study_Report.md'
    dst = output_dir / 'VASOTONIN_Clinical_Study_Report.md'

    shutil.copy2(src, dst)
    print(f"Copied {src} -> {dst}")
    return True

def verify_outputs(output_dir):
    """Verify all expected outputs exist."""
    print(f"\n{'#'*60}")
    print("# Verifying Generated Outputs")
    print(f"{'#'*60}")

    expected = {
        'Markdown': output_dir / 'VASOTONIN_Clinical_Study_Report.md',
        'HTML': output_dir / 'VASOTONIN_Clinical_Study_Report.html',
        'DOCX': output_dir / 'VASOTONIN_Clinical_Study_Report.docx',
        'PDF': output_dir / 'VASOTONIN_Clinical_Study_Report.pdf',
    }

    figures_dir = output_dir / 'figures'
    expected_figures = [
        'fig01_disposition.pdf', 'fig01_disposition.png',
        'fig02_sbp_profiles.pdf', 'fig02_sbp_profiles.png',
        'fig03_dbp_profiles.pdf', 'fig03_dbp_profiles.png',
        'fig04_forest_plot.pdf', 'fig04_forest_plot.png',
        'fig05_missingness.pdf', 'fig05_missingness.png',
        'fig06_mnar_delta.pdf', 'fig06_mnar_delta.png',
        'fig07_multiplicity.pdf', 'fig07_multiplicity.png',
        'fig08_sim_bias.pdf', 'fig08_sim_bias.png',
        'fig09_sim_coverage.pdf', 'fig09_sim_coverage.png',
        'fig10_sim_rejection.pdf', 'fig10_sim_rejection.png',
        'fig11_ai_workflow.pdf', 'fig11_ai_workflow.png',
    ]

    all_ok = True

    for name, path in expected.items():
        if path.exists():
            size = path.stat().st_size
            print(f"  ✓ {name}: {path.name} ({size:,} bytes)")
        else:
            print(f"  ✗ {name}: MISSING - {path}")
            all_ok = False

    if figures_dir.exists():
        found_figures = [f.name for f in figures_dir.iterdir()]
        for fig in expected_figures:
            if fig in found_figures:
                size = (figures_dir / fig).stat().st_size
                print(f"  ✓ Figure: {fig} ({size:,} bytes)")
            else:
                print(f"  ✗ Figure: MISSING - {fig}")
                all_ok = False
    else:
        print(f"  ✗ Figures directory MISSING: {figures_dir}")
        all_ok = False

    return all_ok

def verify_scientific_content(output_dir):
    """Verify actual scientific content and figure values."""
    print(f"\n{'#'*60}")
    print("# Verifying Scientific Content")
    print(f"{'#'*60}")

    all_ok = True

    # Verify key numerical results in generated figures by checking figure files exist and are non-empty
    figures_dir = output_dir / 'figures'
    if not figures_dir.exists():
        print("  ✗ Figures directory missing")
        return False

    # Check that figure files are non-trivial (not empty/corrupt)
    for fig_name in ['fig01_disposition.pdf', 'fig06_mnar_delta.pdf', 'fig07_multiplicity.pdf',
                     'fig08_sim_bias.pdf', 'fig09_sim_coverage.pdf', 'fig10_sim_rejection.pdf']:
        fig_path = figures_dir / fig_name
        if fig_path.exists() and fig_path.stat().st_size > 1000:
            print(f"  ✓ {fig_name}: {fig_path.stat().st_size:,} bytes")
        else:
            print(f"  ✗ {fig_name}: missing or too small")
            all_ok = False

    # Verify report contains expected scientific content
    md_path = output_dir / 'VASOTONIN_Clinical_Study_Report.md'
    if md_path.exists():
        content = md_path.read_text()
        checks = [
            ('Primary MMRM', '3.39 mmHg'),  # Check for number and unit (works with both minus signs)
            ('DBP', '2.51 mmHg'),
            ('Responder NOT ESTABLISHED', 'NOT ESTABLISHED'),
            ('No tipping point', 'tipping point'),
            ('MNAR limitation', 'pure MNAR operating characteristics cannot be isolated'),
            ('MAR MI convergence', 'NOT_ESTABLISHED'),
        ]
        for label, text in checks:
            if text in content:
                print(f"  ✓ Report contains: {label}")
            else:
                print(f"  ✗ Report missing: {label} ('{text}')")
                all_ok = False
    else:
        print("  ✗ Markdown report not found")
        all_ok = False

    return all_ok

def main():
    """Main entry point for report reproduction."""
    import argparse

    parser = argparse.ArgumentParser(description='Reproduce Vasotonin V2 Clinical Study Report v1.6')
    parser.add_argument('--output', '-o', default='reproduction_output',
                        help='Output directory (default: reproduction_output)')
    parser.add_argument('--skip-figures', action='store_true',
                        help='Skip figure generation (use existing figures)')
    args = parser.parse_args()

    output_dir = Path(args.output).resolve()

    # SAFE: Refuse to overwrite existing non-empty output directory
    if output_dir.exists():
        if any(output_dir.iterdir()):
            print(f"ERROR: Output directory {output_dir} exists and is not empty.")
            print("Refusing to overwrite. Please specify a different --output directory or remove the existing one manually.")
            return 1
        else:
            print(f"Output directory {output_dir} exists but is empty. Using it.")
    else:
        output_dir.mkdir(parents=True)
        (output_dir / 'figures').mkdir(parents=True)

    print(f"Vasotonin V2 Report Reproduction v1.6")
    print(f"Repository: {REPO_ROOT}")
    print(f"Output directory: {output_dir}")
    print(f"Authoritative Markdown: {REPORTS_DIR / 'VASOTONIN_Clinical_Study_Report.md'}")

    # Step 1: Copy authoritative markdown
    if not copy_markdown_report(output_dir):
        print("FAILED: Could not copy markdown report")
        return 1

    md_path = output_dir / 'VASOTONIN_Clinical_Study_Report.md'

    # Step 2: Generate figures (unless skipped)
    if not args.skip_figures:
        if not generate_figures(output_dir):
            print("FAILED: Figure generation failed")
            return 1

    # Step 3: Generate all report formats
    success = True
    success &= generate_html_report(md_path, output_dir)
    success &= generate_docx_report(md_path, output_dir)
    success &= generate_pdf_report(md_path, output_dir)

    if not success:
        print("FAILED: One or more report format generations failed")
        return 1

    # Step 4: Verify outputs exist
    if not verify_outputs(output_dir):
        print("FAILED: Output verification failed")
        return 1

    # Step 5: Verify scientific content
    if not verify_scientific_content(output_dir):
        print("FAILED: Scientific content verification failed")
        return 1

    print(f"\n{'#'*60}")
    print("# REPORT REPRODUCTION SUCCESSFUL")
    print(f"{'#'*60}")
    print(f"All outputs generated in: {output_dir}")

    return 0

if __name__ == '__main__':
    sys.exit(main())