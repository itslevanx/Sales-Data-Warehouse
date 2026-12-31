"""Smoke test opcional con Playwright y Chromium; sin conexión a servicios externos."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    chromium = os.environ.get("CHROMIUM_PATH")
    browser = p.chromium.launch(headless=True, executable_path=chromium, args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1440,"height":1100},device_scale_factor=1)
    errors = []
    external = []
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("request",lambda req: external.append(req.url) if req.url.startswith(("http://","https://")) else None)
    page.goto((root/"dashboard/index.html").as_uri())
    assert page.locator("#orders").inner_text() in {"2,400","2400","2.400"}
    all_rows=page.locator("#scope").inner_text()
    assert "4,117" in all_rows or "4117" in all_rows or "4.117" in all_rows
    screenshots=root/"docs"
    if os.environ.get("SAVE_SCREENSHOT")=="1":
        page.screenshot(path=str(screenshots/"dashboard-desktop.png"),full_page=True)
    page.select_option("#region","Norte")
    assert page.locator("#scope").inner_text()!=all_rows
    assert page.locator("#orders").inner_text() not in {"0","2,400","2400","2.400"}
    with page.expect_download() as event:
        page.click("#download")
    assert event.value.suggested_filename=="ventas_filtradas.csv"
    page.click("#reset")
    assert page.locator("#scope").inner_text()==all_rows
    page.select_option("#from","2026-12"); page.select_option("#to","2026-01")
    assert page.locator("#scope").inner_text()=="Rango de fechas inválido"
    assert page.locator("#download").is_disabled()
    page.click("#reset")
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    if os.environ.get("SAVE_SCREENSHOT")=="1":
        page.screenshot(path=str(screenshots/"dashboard-mobile.png"),full_page=True)
    browser.close()
    assert not errors, errors
    assert not external, external
    print("Dashboard: filtros, reinicio, CSV, rango inválido, responsive y cero solicitudes externas OK")
