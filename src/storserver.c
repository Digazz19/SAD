#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/types.h>

#include "remote.h"
#include "metaindex.h"

#define SPATH "/home/vagrant/server/"
int server_fd;
Index* index_meta;  // estrutura global para os metadados

void intHandler(int dummy) {
    printf("Server shutting down\n");
    close(server_fd);
    index_destroy(index_meta);
    exit(0);
}

// Constrói o path absoluto no servidor
void handle_path(char* oldpath, char* newpath) {
    snprintf(newpath, PSIZE, "%s%s", SPATH, oldpath + 8); // remove "/backend" (~8 caracteres)
}

// Operação WRITE (dummy + armazenamento de metadados)
void handle_write(int socket_fd, MSG m) {
    char path[PSIZE];
    handle_path(m.path, path);

    printf("Server: message received for oldpath: %s newpath: %s\n", m.path, path);

    // Cria ficheiro se não existir
    int fd = open(path, O_WRONLY | O_CREAT, 0644);
    if (fd < 0) {
        perror("open");
        strcpy(m.buffer, "write failed");
    } else {
        write(fd, m.buffer, strlen(m.buffer)); // escreve dados fictícios
        close(fd);

        // Obtém metadados
        struct stat st;
        if (stat(path, &st) == 0) {
            Indexmeta meta;
            meta.size = st.st_size;
            meta.atime = st.st_atime;
            meta.mtime = st.st_mtime;
            meta.ctime = st.st_ctime;
            meta.mode = st.st_mode;
            meta.uid = st.st_uid;
            meta.gid = st.st_gid;
            snprintf(meta.location, sizeof(meta.location), "%s", path);

            index_add(index_meta, m.path, meta);
        }

        strcpy(m.buffer, "write received");
    }

    write(socket_fd, &m, sizeof(m));
}

// Operação STAT (getattr remoto)
void handle_stat(int socket_fd, MSG m) {
    char path[PSIZE];
    handle_path(m.path, path);

    Indexmeta meta;
    memset(&meta, 0, sizeof(meta));

    if (index_get(index_meta, m.path, &meta) == 0) {
        snprintf(m.buffer, sizeof(m.buffer),
            "size=%ld mode=%o uid=%d gid=%d atime=%ld mtime=%ld ctime=%ld",
            meta.size, meta.mode, meta.uid, meta.gid,
            meta.atime, meta.mtime, meta.ctime
        );
    } else {
        strcpy(m.buffer, "stat failed");
    }

    write(socket_fd, &m, sizeof(m));
}

// Operação READ (placeholder)
void handle_read(int socket_fd, MSG m) {
    char path[PSIZE];
    handle_path(m.path, path);

    strcpy(m.buffer, "read not implemented");
    write(socket_fd, &m, sizeof(m));
}

int main(int argc, char const* argv[]) {
    signal(SIGINT, intHandler);

    struct sockaddr_in address;
    socklen_t addrlen = sizeof(address);

    index_meta = index_init();
    if (!index_meta) {
        fprintf(stderr, "Failed to initialize index\n");
        exit(EXIT_FAILURE);
    }

    if ((server_fd = socket(AF_INET, SOCK_STREAM, 0)) < 0) {
        perror("socket failed");
        exit(EXIT_FAILURE);
    }

    memset(&address, 0, sizeof(address));
    address.sin_family = AF_INET;
    address.sin_addr.s_addr = INADDR_ANY;
    address.sin_port = htons(PORT);

    if (bind(server_fd, (struct sockaddr*)&address, sizeof(address)) < 0) {
        perror("bind failed");
        exit(EXIT_FAILURE);
    }

    if (listen(server_fd, LISTEN_BACKLOG) < 0) {
        perror("listen");
        exit(EXIT_FAILURE);
    }

    while (1) {
        int new_socket = accept(server_fd, (struct sockaddr*)&address, &addrlen);
        if (new_socket < 0) {
            perror("accept");
            continue;
        }

        ssize_t res;
        MSG m;
        while ((res = read(new_socket, &m, sizeof(m))) > 0) {
            switch (m.op) {
                case WRITE:
                    handle_write(new_socket, m);
                    break;
                case READ:
                    handle_read(new_socket, m);
                    break;
                case STAT:
                    handle_stat(new_socket, m);
                    break;
                default:
                    printf("Unknown operation: %d\n", m.op);
            }
        }

        close(new_socket);
    }

    close(server_fd);
    return 0;
}

// NADA
