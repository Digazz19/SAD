#define FUSE_USE_VERSION 31

#include <fuse3/fuse.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdlib.h>
#include "remote.h"

// NADA

int client_fd; // Global socket descriptor para comunicação com o servidor

// Função getattr (stat) – usada por praticamente todas as operações POSIX
static int xmp_getattr(const char *path, struct stat *stbuf, struct fuse_file_info *fi) {
    (void) fi; // Não usado

    int res = rstat(client_fd, path, stbuf);
    if (res == 0)
        return 0;
    else
        return -ENOENT;
}

static int xmp_read(const char *path, char *buf, size_t size, off_t offset, struct fuse_file_info *fi) {
    (void) fi; // Não usado

    ssize_t res = rpread(client_fd, path, buf, size, offset);
    if (res < 0)
        return -EIO;
    return (int)res;
}

static int xmp_write(const char *path, const char *buf, size_t size, off_t offset, struct fuse_file_info *fi) {
    (void) fi; // Não usado

    ssize_t res = rpwrite(client_fd, path, buf, size, offset);
    if (res < 0)
        return -EIO;
    return (int)res;
}

// Open pode ser um stub
static int xmp_open(const char *path, struct fuse_file_info *fi) {
    // Apenas verifica se o ficheiro pode ser acedido com getattr
    struct stat st;
    int res = rstat(client_fd, path, &st);
    return res == 0 ? 0 : -ENOENT;
}

// Create (opcional): criação de ficheiros (depende do design do servidor)
static int xmp_create(const char *path, mode_t mode, struct fuse_file_info *fi) {
    // Pode ser mapeado para uma chamada de write vazia (offset 0)
    const char *empty = "";
    ssize_t res = rpwrite(client_fd, path, empty, 0, 0);
    return res < 0 ? -EIO : 0;
}

// Inicialização da FUSE
static void *xmp_init(struct fuse_conn_info *conn, struct fuse_config *cfg) {
    (void) conn;
    cfg->use_ino = 1;

    client_fd = connect_server();
    if (client_fd < 0) {
        fprintf(stderr, "Erro ao conectar ao servidor remoto\n");
        exit(1);
    }

    printf("Cliente: conexão com o servidor estabelecida (fd=%d)\n", client_fd);
    return NULL;
}

// Finalização da FUSE
static void xmp_destroy(void *private_data) {
    close_server(client_fd);
    printf("Cliente: conexão com o servidor fechada\n");
}

// Tabela de operações FUSE
static struct fuse_operations xmp_oper = {
    .getattr = xmp_getattr,
    .read = xmp_read,
    .write = xmp_write,
    .open = xmp_open,
    .create = xmp_create,
    .init = xmp_init,
    .destroy = xmp_destroy,
};

int main(int argc, char *argv[]) {
    return fuse_main(argc, argv, &xmp_oper, NULL);
}
