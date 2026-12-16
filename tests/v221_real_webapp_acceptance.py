"""Execute the official compiled WebApp in a real disposable offline browser."""
import re
import shutil
import socket
import sys
import threading
from playwright.sync_api import sync_playwright
from lib.v221_webapp_runtime import load_bundle, preview


def main(cache):
    assert socket.if_nameindex() == [(1, "lo")], "loopback-only network required"
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    assert chrome, "real browser unavailable"
    files = load_bundle(cache)
    with preview(files) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            origin = "http://127.0.0.1:%d" % server.server_port
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=chrome, headless=True,
                                            args=["--disable-background-networking"])
                print("WEBAPP_BROWSER_VERSION=" + browser.version)
                try:
                    context = browser.new_context(service_workers="block")
                    page = context.new_page()
                    errors = []
                    page.on("pageerror", lambda _: errors.append("runtime exception"))
                    response = page.goto(origin+"/web3/", wait_until="domcontentloaded")
                    assert response and response.status == 200
                    nav = page.locator("nav")
                    nav.wait_for(timeout=20000)
                    for name, chain in [("Mainnet", "4735489"), ("Testnet", "4735490")]:
                        nav.get_by_role("button", name=re.compile(name)).click()
                        page.get_by_text(chain, exact=True).wait_for()
                    nav.get_by_role("button", name=re.compile("Download")).click()
                    page.get_by_role("heading", name="Node Installer v2.2.0").wait_for()
                    page.reload(wait_until="domcontentloaded")
                    nav.wait_for(timeout=20000)
                    assert not errors, "browser runtime exception"
                    context.close()
                finally:
                    browser.close()
        finally:
            server.shutdown()
            thread.join(5)
    print("R2B2_WEBAPP_OFFICIAL_ISOLATED_BROWSER=PASS")
    print("WEBAPP_V220_PUBLIC_RELEASE_BINDING=PASS")
    print("WEBAPP_PRODUCTION_RPC_AND_DEPLOYMENT=NOT_TESTED")


if __name__ == "__main__":
    main(sys.argv[1])
