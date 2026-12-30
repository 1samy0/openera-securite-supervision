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

    // Taille max des fichiers : 150 Mo
    maxUploadSize: 150 * 1024 * 1024,

    // Clés publiques des administrateurs (à renseigner localement)
    adminKeys: ["[CHANGE_ME]"],
};
