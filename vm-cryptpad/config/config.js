module.exports = {
    httpUnsafeOrigin: 'https://openera.example.com',
    domain: 'https://openera.example.com',
    httpSafeOrigin: 'https://openera.example.com',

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
