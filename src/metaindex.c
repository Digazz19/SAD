#include "metaindex.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// NADA

Index* index_init() {
    Index *index = malloc(sizeof(Index));
    if (!index) return NULL;

    index->htable = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, g_free);
    pthread_mutex_init(&index->mutex, NULL);
    pthread_cond_init(&index->cond, NULL);

    return index;
}

int index_add(Index *index, char* key, Indexmeta meta) {
    pthread_mutex_lock(&index->mutex);

    if (g_hash_table_contains(index->htable, key)) {
        pthread_mutex_unlock(&index->mutex);
        return -1;
    }

    char *nkey = strdup(key);
    Indexmeta *value = malloc(sizeof(Indexmeta));
    if (!nkey || !value) {
        pthread_mutex_unlock(&index->mutex);
        return -1;
    }

    memcpy(value, &meta, sizeof(Indexmeta));
    g_hash_table_insert(index->htable, nkey, value);

    pthread_mutex_unlock(&index->mutex);
    return 0;
}

int index_get(Index *index, char* key, Indexmeta *meta) {
    pthread_mutex_lock(&index->mutex);

    Indexmeta *res = g_hash_table_lookup(index->htable, key);
    if (!res) {
        pthread_mutex_unlock(&index->mutex);
        return -1;
    }

    memcpy(meta, res, sizeof(Indexmeta));

    pthread_mutex_unlock(&index->mutex);
    return 0;
}

int index_remove(Index* index, char* key) {
    pthread_mutex_lock(&index->mutex);

    if (!g_hash_table_contains(index->htable, key)) {
        pthread_mutex_unlock(&index->mutex);
        return -1;
    }

    g_hash_table_remove(index->htable, key);

    pthread_mutex_unlock(&index->mutex);
    return 0;
}

void index_destroy(Index* index) {
    g_hash_table_destroy(index->htable);
    pthread_mutex_destroy(&index->mutex);
    pthread_cond_destroy(&index->cond);
    free(index);
}
