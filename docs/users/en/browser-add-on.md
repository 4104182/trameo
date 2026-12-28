# Browser add-on

The add-on **Save to Trameo** saves the page shown in your browser to your [reading list](organize/reading-list.md): its address, its title, its text without the menus and the ads, and its images. It works in Firefox 140 or later, in Firefox for Android 142 or later, and in Chrome, Edge and Brave 121 or later.

## Installing

The add-on is not in the stores of the browsers: take its file from the page of the Trameo release, [on GitHub](https://github.com/amigne/trameo/releases). Ask the administrator of your server which version to take.

### Firefox

1. In Firefox, click `Trameo-<version>-firefox.xpi` on the page of the release.
2. Allow the site to install an add-on, then click "Add".

The button of the add-on appears beside the address bar.

### Chrome, Edge and Brave

1. Download `Trameo-<version>-chromium.zip` and extract it to a folder that you will keep: the browser reads the add-on from there.
2. Open `chrome://extensions` (`edge://extensions` in Edge, `brave://extensions` in Brave).
3. Turn on "Developer mode", click "Load unpacked", then choose the folder.
4. Pin the add-on, from the menu of the extensions beside the address bar, to keep its button in sight.

### Firefox for Android

1. On the phone, download `Trameo-<version>-firefox.xpi` from the page of the release. If Firefox offers to install it, accept: the next steps are not needed.
2. In the menu of Firefox, open "Settings", then "About Firefox", and tap the Firefox logo five times.
3. Go back to "Settings", tap "Install extension from file", choose the file, then tap "Add".

The add-on is in the menu of Firefox, under "Extensions".

## Connecting to your server

1. Click the button of the add-on, then **Connect**. Its settings open in a tab.
2. Type the address of your Trameo server, then click **Connect**. The browser asks whether the add-on may reach this server: allow it.
3. Trameo opens in another tab. Sign in if needed, check that both tabs show the same code, then click **Allow**.

![Connecting the add-on](images/addon-connect.png)

The add-on can only add pages to your reading list. It can read nothing in Trameo.

## Saving a page

Open the page, then click the button of the add-on. It saves at once, and says when it is done. You can close its window before: the button then shows "✓" once the page is saved, or "!" if it was not. Click it again to know more.

![A page saved](images/addon-saved.png)

- If the add-on finds no article in the page, it saves the address and the title only, and says so.
- If the server does not answer or refuses the page, it says so: click **Try again**.
- A page already in the reading list comes back to **To read**, with its content as it was.

The add-on reads a page only when you click its button, and sends it only to your server.

## On a phone

In Firefox for Android, open the page, then tap **Save to Trameo** in the menu of Firefox, under "Extensions". The add-on works as on a computer.

![A page saved, on a phone](images/addon-phone-saved.png)

To connect it, go back to the tab of the add-on once you have allowed it in Trameo. If Android has closed this tab, open the add-on again and tap **Connect**: it takes up where it was.

![The settings of the add-on, on a phone](images/addon-phone-settings.png)

## Images

The images that the site lets the page read are copied to Trameo. Many sites keep theirs at another address, which the browser protects: those stay links to the original image.

To copy these too, open **Settings** from the button of the add-on, tick **Copy images from every site**, and accept what the browser asks. The add-on then has the right to read every site; it uses it only for the images of the pages you save. Untick the box to take this right back.

![The settings of the add-on](images/addon-settings.png)

## Disconnecting

In the settings of the add-on, click **Disconnect**. You can also do it from Trameo, for example for a lost computer: in **My account** › **API tokens**, click **Revoke** beside "Save to Trameo". The add-on then asks to **Connect again**.

## Updating

- Firefox, on a computer or a phone: install the file of the new version in the same way. It replaces the previous one.
- Chrome, Edge and Brave: replace the content of the folder with that of the new archive, then click the reload button of the add-on in `chrome://extensions`.

The add-on stays connected to your server.

## Limitations

- Only web pages can be saved: neither the pages of the browser itself nor files of your computer. For a PDF, only the address and the title are saved.
- A page is saved as text and images: a video becomes a link, and a form or an application is not kept.
- An image over 8 MB, or in SVG format, stays a link, as do those after the hundredth.
- A text of more than a million characters is cut.
- A page with an extremely long table is kept as plain text, in one block of code.
