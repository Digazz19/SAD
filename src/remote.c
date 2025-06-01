#include "remote.h"

int connect_server(){

	int client_fd;
    struct sockaddr_in serv_addr;
    
    // Creating socket file descriptor
    // https://man7.org/linux/man-pages/man2/socket.2.html
    if ((client_fd = socket(AF_INET, SOCK_STREAM, 0)) < 0) {
        printf("\n Socket creation error \n");
        return -1;
    }

    serv_addr.sin_family = AF_INET;
    serv_addr.sin_port = htons(PORT);

    printf("Conectando ao servidor %s:%d...\n", IP, PORT);

    // Convert IPv4 and IPv6 addresses from text to binary form
    if (inet_pton(AF_INET, IP, &serv_addr.sin_addr) <= 0) {
        printf("\nInvalid address/ Address not supported \n");
        return -1;
    }

    //connect to server 
    if (connect(client_fd, (struct sockaddr*)&serv_addr, sizeof(serv_addr)) < 0) {
        printf("\nConnection Failed \n");
        return -1;
    }

    printf("Conexão estabelecida com sucesso!\n");
    return client_fd;
}


void close_server(int client_fd){

	//closing the connected socket
    close(client_fd);

}


//TODO ex 1 - dummy example
ssize_t rpwrite(int client_fd, const char* path, const char *buffer, size_t size, off_t offset){
    MSG m;
    m.op = WRITE;
    strcpy(m.path, path);
    memcpy(m.buffer, buffer, size);
    m.size = size;
    m.offset = offset;

    // Send write request to server
    if (write(client_fd, &m, sizeof(m)) < 0) {
        perror("Client: Failed to send write request");
        return -1;
    }

    // Wait for server response
    if (read(client_fd, &m, sizeof(m)) < 0) {
        perror("Client: Failed to receive write response");
        return -1;
    }

    return m.res;
}

//TODO ex2
ssize_t rpread(int client_fd, const char* path, char *buffer, size_t size, off_t offset) {
    MSG m;
    m.op = READ;  // Operação de leitura
    strcpy(m.path, path);
    m.size = size;
    m.offset = offset;

    // Envia a requisição de leitura ao servidor
    if (write(client_fd, &m, sizeof(m)) < 0) {
        perror("Client: Failed to send read request");
        return -1;
    }

    // Recebe a resposta do servidor
    if (read(client_fd, &m, sizeof(m)) < 0) {
        perror("Client: Failed to receive read response");
        return -1;
    }

    // Copia os dados recebidos para o buffer do usuário
    if (m.res > 0) {
        memcpy(buffer, m.buffer, m.res);
    }

    return m.res;  // Retorna o número de bytes lidos (ou -1 em caso de erro)
}

//TODO ex3
int rstat(int client_fd, const char* path, struct stat *stbuf) {
    MSG m;
    m.op = STAT;
    strcpy(m.path, path);

    // Envia requisição ao servidor
    if (write(client_fd, &m, sizeof(m)) < 0) {
        perror("Client: Failed to send stat request");
        return -1;
    }

    // Recebe resposta do servidor
    if (read(client_fd, &m, sizeof(m)) < 0) {
        perror("Client: Failed to receive stat response");
        return -1;
    }

    // Copia apenas o tamanho do arquivo (st_size) para a struct local
    if (m.res == 0) {
        stbuf->st_size = m.st.st_size;  // Atualiza apenas o tamanho
    }

    return m.res;  // 0 para sucesso, -1 para erro
}

int rpunlink(int client_fd, const char* path) {
    MSG m;
    m.op = UNLINK;
    strncpy(m.path, path, PSIZE - 1);  // Evita overflow

    // Envia requisição
    if (write(client_fd, &m, sizeof(m)) < 0) {
        perror("Client: Failed to send unlink request");
        return -1;
    }

    // Espera resposta
    if (read(client_fd, &m, sizeof(m)) < 0) {
        perror("Client: Failed to receive unlink response");
        return -1;
    }

    return m.res;  // 0 para sucesso, -1 para erro
}