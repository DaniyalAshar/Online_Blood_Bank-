-- MySQL dump 10.13  Distrib 8.0.43, for Win64 (x86_64)
--
-- Host: localhost    Database: blood_bank
-- ------------------------------------------------------
-- Server version	8.0.43

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `blood_requests`
--

DROP TABLE IF EXISTS `blood_requests`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `blood_requests` (
  `id` int NOT NULL AUTO_INCREMENT,
  `patient_name` varchar(100) NOT NULL,
  `phone` varchar(20) NOT NULL,
  `city` varchar(100) NOT NULL,
  `blood_group` enum('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL,
  `units` int NOT NULL DEFAULT '1',
  `status` enum('Pending','Contacted','Fulfilled') NOT NULL DEFAULT 'Pending',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `blood_requests`
--

LOCK TABLES `blood_requests` WRITE;
/*!40000 ALTER TABLE `blood_requests` DISABLE KEYS */;
INSERT INTO `blood_requests` VALUES (1,'Daniyal Ashar','9156186820','Amravati','B+',1,'Pending','2026-10-25 08:54:29'),(2,'Affan Ahmad Khan','9022815214','Mumbai','AB+',1,'Pending','2026-11-03 09:19:08');
/*!40000 ALTER TABLE `blood_requests` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `donors`
--

DROP TABLE IF EXISTS `donors`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `donors` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `phone` varchar(20) NOT NULL,
  `city` varchar(100) NOT NULL,
  `blood_group` enum('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `contact_public` tinyint(1) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `donors`
--

LOCK TABLES `donors` WRITE;
/*!40000 ALTER TABLE `donors` DISABLE KEYS */;
INSERT INTO `donors` VALUES (1,'Daniyal Ashar','+919156185820','Amravati','B+','2026-10-25 08:09:49',0),(2,'Affan Ahmad Khan','9022815214','Amravati','A+','2026-10-25 08:57:20',0),(3,'Mohd Marjan','9325676669','Amravati','A-','2026-10-25 08:58:21',0),(4,'Arbab Ahmad','9527599698','Amravati','AB+','2026-10-25 08:59:07',0),(5,'Mohd Rehan','9766764145','Amravati','AB-','2026-10-25 09:00:24',0),(6,'Abdul Shoeb','7304440519','Pune','AB+','2026-10-26 16:33:34',0),(7,'Armam Khan','4776845541','Mumbai','O+','2026-10-26 16:34:16',0),(8,'Aman khan','1111111111','Mumbai','B-','2026-10-26 16:50:04',0),(9,'Aman khan','1111111111','Mumbai','O+','2026-11-04 18:48:07',0),(10,'Aman khan','1111111111','Mumbai','O-','2026-11-18 10:25:14',0),(11,'ayush varma','1234567891','Amravati','O+','2026-12-17 07:30:21',1);
/*!40000 ALTER TABLE `donors` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `email` varchar(255) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `phone` varchar(20) DEFAULT NULL,
  `blood_group` varchar(3) DEFAULT NULL,
  `city` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `email` (`email`)
) ENGINE=InnoDB AUTO_INCREMENT=89 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES (1,'Daniyal','daniyal@gmail.com','YAHAN_HASH_PASTE_KARO','2026-11-30 07:35:38',NULL,NULL,NULL),(3,'Daniyal','daniyalashar@gmail.com','daniyal@123','2026-11-30 07:38:57',NULL,NULL,NULL),(4,'Daniyal Ashar','shoeb@gmail.com','pbkdf2_sha256$2f43b781e57a7bb571b824b03ce57df7$f5d7c3ed5096b7fb9fcce5c6d947a3d67d165d2573f7de066a94c9506cacc9d3','2026-12-03 18:37:06',NULL,NULL,NULL),(7,'Daniyal Ashar','danital@gmail.com','pbkdf2_sha256$ca181446865cebd8d23c48c968b7019c$87245befe3011b15d951993681f84dfaa8e13b4d37051334f0465f2ee69148cc','2026-12-03 18:37:26',NULL,NULL,NULL),(8,'Daniyal Ashar','skdaniyalashar@gmail.com','pbkdf2_sha256$8f17d9fd34388440b2352e1184ae6879$b81dd521c62f6669853cbaf203af181704fcfde5430e0188eb35f430f73c3553','2026-12-06 09:30:20',NULL,NULL,NULL),(19,'Daniyal Ashar','dnlashar@gmail.com','pbkdf2_sha256$b8f038bbaec4554dc4d77e21ca830d6b$14b8d147678f6dc46a0edeef85d9825f7e6fa2c1a0da5da8a36e329cd6dd49ca','2026-12-08 14:48:44',NULL,NULL,NULL),(35,'Daniyal Ashar','skdaniyalashae@gmail.com','pbkdf2_sha256$e9a94105492534671be5e08d06659965$63da473c2a41b8e7206ceb80ae54c9bdf02f209c4c8a27fd18ed973bdee02b7f','2026-12-08 15:13:02',NULL,NULL,NULL),(42,'Daniyal Ashar','dnlashar@outlook.com','pbkdf2_sha256$9fbc734a9204e53b2fa14ddf645f74ef$b7a29516ac6189135508b338d57eb0d68c5666cc0f8cbd005239ef0f637a8c39','2026-12-16 06:23:20',NULL,NULL,NULL),(87,'ayush varma','ayushvarma@gmail.com','pbkdf2_sha256$c4ac23b747e9b09e7209b2f007872136$3aa8d0af3844f0f5dd2a61fe6341355205e3fec1570d5d515eb6cacbe42a8476','2026-12-17 07:32:44',NULL,NULL,NULL);
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-17 14:08:18
