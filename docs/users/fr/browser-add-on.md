# Extension de navigateur

L'extension **Enregistrer dans Trameo** enregistre la page affichée par votre navigateur dans votre [liste « À lire »](organize/reading-list.md) : son adresse, son titre, son texte sans les menus ni les publicités, et ses images. Elle fonctionne dans Firefox 140 ou plus récent, dans Firefox pour Android 142 ou plus récent, et dans Chrome, Edge et Brave 121 ou plus récents.

## Installer

L'extension n'est pas dans les magasins des navigateurs : prenez son fichier sur la page de la version de Trameo, [sur GitHub](https://github.com/amigne/trameo/releases). Demandez à l'administrateur de votre serveur quelle version prendre.

### Firefox

1. Dans Firefox, cliquez sur `Trameo-<version>-firefox.xpi` sur la page de la version.
2. Autorisez le site à installer une extension, puis cliquez sur « Ajouter ».

Le bouton de l'extension apparaît à côté de la barre d'adresse.

### Chrome, Edge et Brave

1. Téléchargez `Trameo-<version>-chromium.zip` et extrayez-le dans un dossier que vous garderez : le navigateur y lit l'extension.
2. Ouvrez `chrome://extensions` (`edge://extensions` dans Edge, `brave://extensions` dans Brave).
3. Activez le « Mode développeur », cliquez sur « Charger l'extension non empaquetée », puis choisissez le dossier.
4. Épinglez l'extension, depuis le menu des extensions à côté de la barre d'adresse, pour garder son bouton sous les yeux.

### Firefox pour Android

1. Sur le téléphone, téléchargez `Trameo-<version>-firefox.xpi` depuis la page de la version. Si Firefox propose de l'installer, acceptez : les étapes suivantes sont inutiles.
2. Dans le menu de Firefox, ouvrez « Paramètres », puis « À propos de Firefox », et touchez cinq fois le logo de Firefox.
3. Revenez aux « Paramètres », touchez « Installer une extension depuis un fichier », choisissez le fichier, puis touchez « Ajouter ».

L'extension se trouve dans le menu de Firefox, sous « Extensions ».

## Connecter l'extension à votre serveur

1. Cliquez sur le bouton de l'extension, puis sur **Connecter**. Ses paramètres s'ouvrent dans un onglet.
2. Saisissez l'adresse de votre serveur Trameo, puis cliquez sur **Connecter**. Le navigateur demande si l'extension peut joindre ce serveur : autorisez-la.
3. Trameo s'ouvre dans un autre onglet. Connectez-vous si besoin, vérifiez que les deux onglets affichent le même code, puis cliquez sur **Autoriser**.

![Connecter l'extension](images/addon-connect.png)

L'extension peut seulement ajouter des pages à votre liste « À lire ». Elle ne peut rien lire dans Trameo.

## Enregistrer une page

Ouvrez la page, puis cliquez sur le bouton de l'extension. Elle enregistre aussitôt, et dit quand c'est fait. Vous pouvez fermer sa fenêtre avant : le bouton affiche alors « ✓ » une fois la page enregistrée, ou « ! » si elle ne l'a pas été. Cliquez de nouveau dessus pour en savoir plus.

![Une page enregistrée](images/addon-saved.png)

- Si l'extension ne trouve pas d'article dans la page, elle enregistre seulement l'adresse et le titre, et le dit.
- Si le serveur ne répond pas ou refuse la page, elle le dit : cliquez sur **Réessayer**.
- Une page déjà présente dans la liste revient dans **À lire**, avec son contenu inchangé.

L'extension ne lit une page que lorsque vous cliquez sur son bouton, et ne l'envoie qu'à votre serveur.

## Sur un téléphone

Dans Firefox pour Android, ouvrez la page, puis touchez **Enregistrer dans Trameo** dans le menu de Firefox, sous « Extensions ». L'extension fonctionne comme sur un ordinateur.

![Une page enregistrée, sur un téléphone](images/addon-phone-saved.png)

Pour la connecter, revenez à l'onglet de l'extension après l'avoir autorisée dans Trameo. Si Android a fermé cet onglet, rouvrez l'extension et touchez **Connecter** : elle reprend où elle en était.

![Les paramètres de l'extension, sur un téléphone](images/addon-phone-settings.png)

## Images

Les images que le site laisse lire à la page sont copiées dans Trameo. Beaucoup de sites gardent les leurs à une autre adresse, que le navigateur protège : celles-là restent des liens vers l'image d'origine.

Pour les copier aussi, ouvrez **Paramètres** depuis le bouton de l'extension, cochez **Copier les images de tous les sites**, et acceptez ce que demande le navigateur. L'extension a alors le droit de lire tous les sites ; elle ne s'en sert que pour les images des pages que vous enregistrez. Décochez la case pour lui retirer ce droit.

![Les paramètres de l'extension](images/addon-settings.png)

## Déconnecter

Dans les paramètres de l'extension, cliquez sur **Déconnecter**. Vous pouvez aussi le faire depuis Trameo, par exemple pour un ordinateur perdu : dans **Mon compte** › **Jetons d'API**, cliquez sur **Révoquer** à côté de « Enregistrer dans Trameo ». L'extension propose alors **Reconnecter**.

## Mettre à jour

- Firefox, sur un ordinateur ou un téléphone : installez le fichier de la nouvelle version de la même façon. Il remplace le précédent.
- Chrome, Edge et Brave : remplacez le contenu du dossier par celui de la nouvelle archive, puis cliquez sur le bouton d'actualisation de l'extension dans `chrome://extensions`.

L'extension reste connectée à votre serveur.

## Limites

- Seules les pages web peuvent être enregistrées : ni les pages du navigateur lui-même, ni les fichiers de votre ordinateur. Pour un PDF, seuls l'adresse et le titre sont enregistrés.
- Une page est enregistrée sous forme de texte et d'images : une vidéo devient un lien, et un formulaire ou une application n'est pas conservé.
- Une image de plus de 8 Mo, ou au format SVG, reste un lien, comme celles qui suivent la centième.
- Un texte de plus d'un million de caractères est coupé.
- Une page avec un tableau extrêmement long est gardée en texte brut, dans un seul bloc de code.
