drop database if exists chat;
create database chat;
use chat;

create table users (
    id INT PRIMARY KEY AUTO_INCREMENT, 
    name VARCHAR(225),
    email VARCHAR(225),
    mobile VARCHAR(225),
    address VARCHAR(225),
    password VARCHAR(225),
    image LONGBLOB
    );


create table friend_requests (
    id INT PRIMARY KEY AUTO_INCREMENT, 
    sender_id INT,
    receiver_id INT
    );

create table friends (
    id INT PRIMARY KEY AUTO_INCREMENT, 
    sender_id INT,
    receiver_id INT
    );


CREATE TABLE chats (
    id INT PRIMARY KEY AUTO_INCREMENT,
    sender_id INT,
    receiver_id INT,
    cypher_text VARBINARY(10000),
    watermark LONGBLOB,
    img VARCHAR(1000),
    sent_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    download_attempt INT DEFAULT 0,
    msg VARCHAR(10000)
);


