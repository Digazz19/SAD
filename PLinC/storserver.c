#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>
#include <fcntl.h>
#include "remote.h"
#include "metaindex.h"

#define SPATH "/home/vagrant/server/"
int server_fd;
Index *fd_cache = NULL;

void intHandler(int dummy) {

    printf("Server shutting down\n");
    close(server_fd);
    exit(0);   
}


//replaces path given by client (fuse) (e.g., /backend/file1.txt with /home/vagrant/server/file1.txt)
void handle_path(char* oldpath, char* newpath) {
    // Extrai apenas o nome do arquivo (último componente do caminho)
    char *filename = strrchr(oldpath, '/');  // Encontra a última barra '/'
    if (filename == NULL) {
        // Se não houver barras, usa o caminho completo como nome de arquivo
        filename = oldpath;
    } else {
        // Avança para o caractere após a barra
        filename++;
    }

    // Constrói o novo caminho no servidor
    strcpy(newpath, SPATH);              // Ex: "/home/vagrant/server/"
    strcat(newpath, filename);           // Ex: "arquivo.txt"
    printf("Converted path: %s -> %s\n", oldpath, newpath);  // Log para depuração
}

//TODO ex1 - dummy example
//Note: Create file if it doesn't exist
void handle_write(int socket_fd, MSG m) {
    char path[PSIZE];
    handle_path(m.path, path);

    printf("Server: handling write for path: %s\n", path);
    
    Indexmeta meta;
    if (index_get(fd_cache, path, &meta) == -1) {
        // Se não existir no cache, abre o arquivo e adiciona
        meta.fd = open(path, O_RDWR | O_CREAT, 0644);
        meta.last_access_time = time(NULL);
        strncpy(meta.full_path, path, PATH_MAX);
        index_add(fd_cache, path, meta);
    }
    
    lseek(meta.fd, m.offset, SEEK_SET);
    m.res = write(meta.fd, m.buffer, m.size);
    write(socket_fd, &m, sizeof(m));
}

void handle_read(int socket_fd, MSG m) {
    char path[PSIZE];
    handle_path(m.path, path);

    Indexmeta meta;
    if (index_get(fd_cache, path, &meta) == -1) {
        meta.fd = open(path, O_RDONLY);  // Abre apenas para leitura
        index_add(fd_cache, path, meta);
    }

    lseek(meta.fd, m.offset, SEEK_SET);
    m.res = read(meta.fd, m.buffer, m.size);
    write(socket_fd, &m, sizeof(m));
}

void handle_stat(int socket_fd, MSG m) {
    char path[PSIZE];
    handle_path(m.path, path);

    Indexmeta meta;
    if (index_get(fd_cache, path, &meta) == -1) {
        meta.fd = open(path, O_RDONLY);  // Abre temporariamente
        close(meta.fd);                  // Não mantém no cache
    }

    m.res = stat(path, &m.st);
    write(socket_fd, &m, sizeof(m));
}

void handle_unlink(int socket_fd, MSG m) {
    char path[PSIZE];
    handle_path(m.path, path);

    Indexmeta meta;
    if (index_get(fd_cache, path, &meta) == 0) {
        close(meta.fd);                // Fecha o FD
        index_remove(fd_cache, path);  // Remove do cache
    }

    m.res = unlink(path);  // Deleta o arquivo
    write(socket_fd, &m, sizeof(m));
}

void handle_mkdir(int socket_fd, MSG m) {
    char server_path[PSIZE];
    handle_path(m.path, server_path);  // Converte caminho virtual para caminho real no servidor

    printf("Servidor: criando diretório '%s' (modo: %o)\n", server_path, m.mode);
    
    // Cria o diretório com as permissões especificadas
    int res = mkdir(server_path, m.mode);
    if (res < 0) {
        m.res = -errno;  // Captura o código de erro
        perror("Erro ao criar diretório");
    } else {
        m.res = 0;  // Sucesso
    }

    // Envia resposta ao cliente
    if (write(socket_fd, &m, sizeof(m)) < 0) {
        perror("Falha ao enviar resposta mkdir");
    }
}

void handle_readdir(int socket_fd, MSG m) {
    char path[PSIZE];
    handle_path(m.path, path);  // Converte caminho FUSE para caminho local

    DIR *dir = opendir(path);
    if (!dir) {
        m.res = -errno;
        write(socket_fd, &m, sizeof(m));
        return;
    }

    struct dirent *entry;
    while ((entry = readdir(dir)) != NULL) {
        // Prepara mensagem com informações da entrada
        MSG response;
        memset(&response, 0, sizeof(response));
        strncpy(response.path, entry->d_name, PSIZE - 1);
        
        // Preenche informações stat básicas
        response.st.st_ino = entry->d_ino;
        response.st.st_mode = entry->d_type << 12;
        
        write(socket_fd, &response, sizeof(response));
    }

    // Envia mensagem vazia para indicar fim da lista
    MSG end_msg;
    memset(&end_msg, 0, sizeof(end_msg));
    write(socket_fd, &end_msg, sizeof(end_msg));

    closedir(dir);
}

void handle_rmdir(int socket_fd, MSG m) {
    char path[PSIZE];
    handle_path(m.path, path);  // Converte caminho FUSE para caminho local
    
    // Verifica se o diretório está vazio antes de remover
    DIR *dir = opendir(path);
    if (dir) {
        struct dirent *entry;
        int is_empty = 1;
        while ((entry = readdir(dir)) != NULL) {
            if (strcmp(entry->d_name, ".") != 0 && strcmp(entry->d_name, "..") != 0) {
                is_empty = 0;
                break;
            }
        }
        closedir(dir);
        
        if (is_empty) {
            m.res = rmdir(path);
        } else {
            m.res = -ENOTEMPTY;  // Código de erro para diretório não vazio
        }
    } else {
        m.res = -errno;
    }
    
    write(socket_fd, &m, sizeof(m));
}

int main(int argc, char const* argv[])
{
    
    signal(SIGINT, intHandler);


    //structure for dealing with internet addresses
    struct sockaddr_in address;

    // Creating socket file descriptor
    // https://man7.org/linux/man-pages/man2/socket.2.html
    if ((server_fd = socket(AF_INET, SOCK_STREAM, 0)) < 0) {
        perror("socket failed");
        exit(EXIT_FAILURE);
    }

    //Initialize struct and parameters
    memset(&address, 0, sizeof(address));
    address.sin_family = AF_INET;
    address.sin_addr.s_addr = INADDR_ANY;
    address.sin_port = htons(PORT);

    // Attaches address to socket
    // https://man7.org/linux/man-pages/man2/bind.2.html
    if (bind(server_fd, (struct sockaddr*) &address, sizeof(address)) < 0) {
        perror("bind failed");
        exit(EXIT_FAILURE);
    }

    // Listen for connections
    //https://man7.org/linux/man-pages/man2/listen.2.html
    if (listen(server_fd, LISTEN_BACKLOG) < 0) {
        perror("listen");
        exit(EXIT_FAILURE);
    }

    fd_cache = index_init();  // Inicializa o cache de FDs
    if (!fd_cache) {
        perror("Failed to initialize FD cache");
        exit(EXIT_FAILURE);
    }

    printf("Servidor iniciado, ouvindo na porta %d...\n", PORT);

    while(1){

        int new_socket;
    
        socklen_t addrlen = sizeof(address);

        //https://man7.org/linux/man-pages/man2/accept.2.html
        if ((new_socket = accept(server_fd, (struct sockaddr*)&address, &addrlen)) < 0) {
            perror("accept");
            exit(EXIT_FAILURE);
        }

        //single threaded server... 
        ssize_t res;
        MSG m;
        while((res = read(new_socket, &m, sizeof(m))>0)){
            
            if(m.op==WRITE){
                handle_write(new_socket, m);
            }
            else if (m.op == READ) {
                handle_read(new_socket, m);
            } else if (m.op == STAT) {
                handle_stat(new_socket, m);
            } else if (m.op == UNLINK) {  
                handle_unlink(new_socket, m);
            }
        }

        close(new_socket);
    }

    
    // closing the listening socket
    close(server_fd);
    index_destroy(fd_cache);
    return 0;
}