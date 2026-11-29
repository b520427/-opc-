def choose_work(page):
    page.locator('.dock [data-act="compose-menu"]').click()
    page.locator('#planet-compose-sheet[open] [data-compose-route="publish"]').click()
