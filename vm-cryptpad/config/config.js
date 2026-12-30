module.exports = {
    httpUnsafeOrigin: process.env.CPAD_MAIN_DOMAIN || 'http://localhost:3000',
    // En local, laisser vide : CryptPad sert alors le bac à sable sur le port 3001
    httpSafeOrigin: process.env.CPAD_SANDBOX_DOMAIN || undefined,

    // Écouter sur toutes les interfaces réseau
    httpAddress: '0.0.0.0',

    websocketPath: '/cryptpad_websocket',

    // Dossiers de stockage
    filePath: './datastore/',
    archivePath: './data/archive',
    pinPath: './data/pins',
    taskPath: './data/tasks',
    blockPath: './block',
    blobPath: './blob',
    blobStagingPath: './blobstage',
    resourcesPath: './resources',

    // Taille max des fichiers : 150 Mo (même valeur dans nginx/cryptpad.conf)
    maxUploadSize: 150 * 1024 * 1024,

    // Clé publique de l'administrateur : à copier depuis les paramètres de son compte CryptPad
    adminKeys: process.env.CPAD_ADMIN_KEY ? [process.env.CPAD_ADMIN_KEY] : [],
};
