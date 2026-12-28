/** The manifest of the add-on, for each family of browsers. */

/** The version a browser takes, numbers only: 0.5.0-dev → 0.5.0, 0.5.0-rc.2 → 0.5.0.2. */
export function numericVersion(version) {
  const [base, pre = ""] = version.split(/-(.*)/s);
  const number = /^rc\.(\d+)$/.exec(pre)?.[1];
  return number ? `${base}.${number}` : base;
}

export function manifest(browser, version) {
  const common = {
    manifest_version: 3,
    name: "__MSG_name__",
    description: "__MSG_description__",
    default_locale: "en",
    version: numericVersion(version),
    homepage_url: "https://github.com/amigne/trameo",
    icons: Object.fromEntries([16, 32, 48, 128].map((n) => [n, `icons/${n}.png`])),
    action: { default_title: "__MSG_name__", default_popup: "popup.html" },
    options_ui: { page: "settings.html", open_in_tab: true },
    // The page shown, only once the button is clicked; nothing of the other tabs.
    permissions: ["activeTab", "scripting", "storage"],
    // Asked for one by one: the server of the person, then every site if they choose to.
    optional_host_permissions: ["*://*/*"],
    // Without `upgrade-insecure-requests`, which Firefox adds by default: a server may be
    // reached over http on a home network.
    content_security_policy: { extension_pages: "script-src 'self'; object-src 'none'" },
  };
  if (browser === "firefox") {
    return {
      ...common,
      // Beside the address, rather than in the list of the add-ons: one click.
      action: { ...common.action, default_area: "navbar" },
      background: { scripts: ["background.js"] },
      browser_specific_settings: {
        gecko: {
          id: "save-to-trameo@trameo",
          strict_min_version: "140.0",
          data_collection_permissions: { required: ["websiteContent", "browsingActivity"] },
        },
        // Firefox for Android (#891): the first version that reads the line above.
        gecko_android: { strict_min_version: "142.0" },
      },
    };
  }
  return {
    ...common,
    version_name: version,
    minimum_chrome_version: "121",
    background: { service_worker: "background.js" },
  };
}
