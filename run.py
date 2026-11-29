"""Regenerate every analysis, chart, report, and website from the included ZIP."""
from src.pipeline import run_analysis

if __name__ == "__main__":
    results = run_analysis()
    from src.presentation import build_presentation
    build_presentation(results)
    from src.sports_common import verify_inputs
    from src.chase import run_chase
    from src.nfl import run_nfl
    from src.soccer import run_soccer
    from src.sports_site import build_sports_site
    verify_inputs()
    chase = run_chase()
    nfl = run_nfl()
    soccer = run_soccer()
    build_sports_site(results, chase, nfl, soccer)
    print("Built the sports portfolio. Preview: python preview.py")
