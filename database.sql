-- MySQL dump 10.13  Distrib 8.4.13, for Win64 (x86_64)
--
-- Host: localhost    Database: attendance_db
-- ------------------------------------------------------
-- Server version	8.4.13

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
-- Table structure for table `attendance_app_attendance`
--

DROP TABLE IF EXISTS `attendance_app_attendance`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attendance_app_attendance` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `date` date NOT NULL,
  `check_in` datetime(6) DEFAULT NULL,
  `check_out` datetime(6) DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `work_hours` decimal(5,2) NOT NULL,
  `overtime_hours` decimal(5,2) NOT NULL,
  `check_in_location` varchar(200) NOT NULL,
  `check_out_location` varchar(200) NOT NULL,
  `check_in_method` varchar(50) NOT NULL,
  `check_out_method` varchar(50) NOT NULL,
  `notes` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `employee_id` bigint NOT NULL,
  `shift_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `attendance_app_attendance_employee_id_date_245c7938_uniq` (`employee_id`,`date`),
  KEY `attendance_app_atten_shift_id_451f5e39_fk_attendanc` (`shift_id`),
  CONSTRAINT `attendance_app_atten_employee_id_39839181_fk_attendanc` FOREIGN KEY (`employee_id`) REFERENCES `attendance_app_employee` (`id`),
  CONSTRAINT `attendance_app_atten_shift_id_451f5e39_fk_attendanc` FOREIGN KEY (`shift_id`) REFERENCES `attendance_app_shift` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `attendance_app_attendance`
--

LOCK TABLES `attendance_app_attendance` WRITE;
/*!40000 ALTER TABLE `attendance_app_attendance` DISABLE KEYS */;
/*!40000 ALTER TABLE `attendance_app_attendance` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `attendance_app_attendancereport`
--

DROP TABLE IF EXISTS `attendance_app_attendancereport`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attendance_app_attendancereport` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `report_type` varchar(20) NOT NULL,
  `start_date` date NOT NULL,
  `end_date` date NOT NULL,
  `total_days` int NOT NULL,
  `present_days` int NOT NULL,
  `absent_days` int NOT NULL,
  `late_days` int NOT NULL,
  `half_days` int NOT NULL,
  `leave_days` int NOT NULL,
  `total_work_hours` decimal(6,2) NOT NULL,
  `total_overtime` decimal(6,2) NOT NULL,
  `generated_at` datetime(6) NOT NULL,
  `employee_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `attendance_app_atten_employee_id_79f4083f_fk_attendanc` (`employee_id`),
  CONSTRAINT `attendance_app_atten_employee_id_79f4083f_fk_attendanc` FOREIGN KEY (`employee_id`) REFERENCES `attendance_app_employee` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `attendance_app_attendancereport`
--

LOCK TABLES `attendance_app_attendancereport` WRITE;
/*!40000 ALTER TABLE `attendance_app_attendancereport` DISABLE KEYS */;
/*!40000 ALTER TABLE `attendance_app_attendancereport` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `attendance_app_department`
--

DROP TABLE IF EXISTS `attendance_app_department`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attendance_app_department` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `code` varchar(20) NOT NULL,
  `description` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`),
  UNIQUE KEY `code` (`code`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `attendance_app_department`
--

LOCK TABLES `attendance_app_department` WRITE;
/*!40000 ALTER TABLE `attendance_app_department` DISABLE KEYS */;
/*!40000 ALTER TABLE `attendance_app_department` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `attendance_app_employee`
--

DROP TABLE IF EXISTS `attendance_app_employee`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attendance_app_employee` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `employee_id` varchar(20) NOT NULL,
  `phone` varchar(15) NOT NULL,
  `address` longtext NOT NULL,
  `fingerprint_id` varchar(50) DEFAULT NULL,
  `face_id` varchar(50) DEFAULT NULL,
  `qr_code` varchar(100) DEFAULT NULL,
  `hire_date` date NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `department_id` bigint DEFAULT NULL,
  `user_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `employee_id` (`employee_id`),
  UNIQUE KEY `user_id` (`user_id`),
  UNIQUE KEY `fingerprint_id` (`fingerprint_id`),
  UNIQUE KEY `face_id` (`face_id`),
  UNIQUE KEY `qr_code` (`qr_code`),
  KEY `attendance_app_emplo_department_id_06f01fbd_fk_attendanc` (`department_id`),
  CONSTRAINT `attendance_app_emplo_department_id_06f01fbd_fk_attendanc` FOREIGN KEY (`department_id`) REFERENCES `attendance_app_department` (`id`),
  CONSTRAINT `attendance_app_employee_user_id_13f5332e_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `attendance_app_employee`
--

LOCK TABLES `attendance_app_employee` WRITE;
/*!40000 ALTER TABLE `attendance_app_employee` DISABLE KEYS */;
/*!40000 ALTER TABLE `attendance_app_employee` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `attendance_app_employeeshift`
--

DROP TABLE IF EXISTS `attendance_app_employeeshift`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attendance_app_employeeshift` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `start_date` date NOT NULL,
  `end_date` date DEFAULT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `employee_id` bigint NOT NULL,
  `shift_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `attendance_app_employees_employee_id_shift_id_sta_6eb7896c_uniq` (`employee_id`,`shift_id`,`start_date`),
  KEY `attendance_app_emplo_shift_id_4182d98e_fk_attendanc` (`shift_id`),
  CONSTRAINT `attendance_app_emplo_employee_id_5c1bfc31_fk_attendanc` FOREIGN KEY (`employee_id`) REFERENCES `attendance_app_employee` (`id`),
  CONSTRAINT `attendance_app_emplo_shift_id_4182d98e_fk_attendanc` FOREIGN KEY (`shift_id`) REFERENCES `attendance_app_shift` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `attendance_app_employeeshift`
--

LOCK TABLES `attendance_app_employeeshift` WRITE;
/*!40000 ALTER TABLE `attendance_app_employeeshift` DISABLE KEYS */;
/*!40000 ALTER TABLE `attendance_app_employeeshift` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `attendance_app_holiday`
--

DROP TABLE IF EXISTS `attendance_app_holiday`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attendance_app_holiday` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(200) NOT NULL,
  `date` date NOT NULL,
  `description` longtext NOT NULL,
  `is_annual` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `attendance_app_holiday`
--

LOCK TABLES `attendance_app_holiday` WRITE;
/*!40000 ALTER TABLE `attendance_app_holiday` DISABLE KEYS */;
/*!40000 ALTER TABLE `attendance_app_holiday` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `attendance_app_leaverequest`
--

DROP TABLE IF EXISTS `attendance_app_leaverequest`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attendance_app_leaverequest` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `start_date` date NOT NULL,
  `end_date` date NOT NULL,
  `reason` longtext NOT NULL,
  `status` varchar(20) NOT NULL,
  `approved_at` datetime(6) DEFAULT NULL,
  `rejected_at` datetime(6) DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `approver_id` int DEFAULT NULL,
  `employee_id` bigint NOT NULL,
  `leave_type_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `attendance_app_leaverequest_approver_id_c70c7f81_fk_auth_user_id` (`approver_id`),
  KEY `attendance_app_leave_employee_id_71f52e7f_fk_attendanc` (`employee_id`),
  KEY `attendance_app_leave_leave_type_id_698c7d41_fk_attendanc` (`leave_type_id`),
  CONSTRAINT `attendance_app_leave_employee_id_71f52e7f_fk_attendanc` FOREIGN KEY (`employee_id`) REFERENCES `attendance_app_employee` (`id`),
  CONSTRAINT `attendance_app_leave_leave_type_id_698c7d41_fk_attendanc` FOREIGN KEY (`leave_type_id`) REFERENCES `attendance_app_leavetype` (`id`),
  CONSTRAINT `attendance_app_leaverequest_approver_id_c70c7f81_fk_auth_user_id` FOREIGN KEY (`approver_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `attendance_app_leaverequest`
--

LOCK TABLES `attendance_app_leaverequest` WRITE;
/*!40000 ALTER TABLE `attendance_app_leaverequest` DISABLE KEYS */;
/*!40000 ALTER TABLE `attendance_app_leaverequest` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `attendance_app_leavetype`
--

DROP TABLE IF EXISTS `attendance_app_leavetype`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attendance_app_leavetype` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `code` varchar(20) NOT NULL,
  `days_per_year` int NOT NULL,
  `is_paid` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`),
  UNIQUE KEY `code` (`code`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `attendance_app_leavetype`
--

LOCK TABLES `attendance_app_leavetype` WRITE;
/*!40000 ALTER TABLE `attendance_app_leavetype` DISABLE KEYS */;
/*!40000 ALTER TABLE `attendance_app_leavetype` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `attendance_app_notification`
--

DROP TABLE IF EXISTS `attendance_app_notification`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attendance_app_notification` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `type` varchar(20) NOT NULL,
  `message` longtext NOT NULL,
  `is_read` tinyint(1) NOT NULL,
  `read_at` datetime(6) DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `employee_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `attendance_app_notif_employee_id_92db9392_fk_attendanc` (`employee_id`),
  CONSTRAINT `attendance_app_notif_employee_id_92db9392_fk_attendanc` FOREIGN KEY (`employee_id`) REFERENCES `attendance_app_employee` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `attendance_app_notification`
--

LOCK TABLES `attendance_app_notification` WRITE;
/*!40000 ALTER TABLE `attendance_app_notification` DISABLE KEYS */;
/*!40000 ALTER TABLE `attendance_app_notification` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `attendance_app_shift`
--

DROP TABLE IF EXISTS `attendance_app_shift`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attendance_app_shift` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `start_time` time(6) NOT NULL,
  `end_time` time(6) NOT NULL,
  `break_duration` int NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `attendance_app_shift`
--

LOCK TABLES `attendance_app_shift` WRITE;
/*!40000 ALTER TABLE `attendance_app_shift` DISABLE KEYS */;
/*!40000 ALTER TABLE `attendance_app_shift` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_group`
--

DROP TABLE IF EXISTS `auth_group`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_group`
--

LOCK TABLES `auth_group` WRITE;
/*!40000 ALTER TABLE `auth_group` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_group_permissions`
--

DROP TABLE IF EXISTS `auth_group_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `group_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_group_permissions`
--

LOCK TABLES `auth_group_permissions` WRITE;
/*!40000 ALTER TABLE `auth_group_permissions` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group_permissions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_permission`
--

DROP TABLE IF EXISTS `auth_permission`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_permission` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=65 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_permission`
--

LOCK TABLES `auth_permission` WRITE;
/*!40000 ALTER TABLE `auth_permission` DISABLE KEYS */;
INSERT INTO `auth_permission` VALUES (1,'Can add log entry',1,'add_logentry'),(2,'Can change log entry',1,'change_logentry'),(3,'Can delete log entry',1,'delete_logentry'),(4,'Can view log entry',1,'view_logentry'),(5,'Can add permission',2,'add_permission'),(6,'Can change permission',2,'change_permission'),(7,'Can delete permission',2,'delete_permission'),(8,'Can view permission',2,'view_permission'),(9,'Can add group',3,'add_group'),(10,'Can change group',3,'change_group'),(11,'Can delete group',3,'delete_group'),(12,'Can view group',3,'view_group'),(13,'Can add user',4,'add_user'),(14,'Can change user',4,'change_user'),(15,'Can delete user',4,'delete_user'),(16,'Can view user',4,'view_user'),(17,'Can add content type',5,'add_contenttype'),(18,'Can change content type',5,'change_contenttype'),(19,'Can delete content type',5,'delete_contenttype'),(20,'Can view content type',5,'view_contenttype'),(21,'Can add session',6,'add_session'),(22,'Can change session',6,'change_session'),(23,'Can delete session',6,'delete_session'),(24,'Can view session',6,'view_session'),(25,'Can add department',7,'add_department'),(26,'Can change department',7,'change_department'),(27,'Can delete department',7,'delete_department'),(28,'Can view department',7,'view_department'),(29,'Can add employee',8,'add_employee'),(30,'Can change employee',8,'change_employee'),(31,'Can delete employee',8,'delete_employee'),(32,'Can view employee',8,'view_employee'),(33,'Can add holiday',9,'add_holiday'),(34,'Can change holiday',9,'change_holiday'),(35,'Can delete holiday',9,'delete_holiday'),(36,'Can view holiday',9,'view_holiday'),(37,'Can add leave type',10,'add_leavetype'),(38,'Can change leave type',10,'change_leavetype'),(39,'Can delete leave type',10,'delete_leavetype'),(40,'Can view leave type',10,'view_leavetype'),(41,'Can add shift',11,'add_shift'),(42,'Can change shift',11,'change_shift'),(43,'Can delete shift',11,'delete_shift'),(44,'Can view shift',11,'view_shift'),(45,'Can add notification',12,'add_notification'),(46,'Can change notification',12,'change_notification'),(47,'Can delete notification',12,'delete_notification'),(48,'Can view notification',12,'view_notification'),(49,'Can add leave request',13,'add_leaverequest'),(50,'Can change leave request',13,'change_leaverequest'),(51,'Can delete leave request',13,'delete_leaverequest'),(52,'Can view leave request',13,'view_leaverequest'),(53,'Can add attendance report',14,'add_attendancereport'),(54,'Can change attendance report',14,'change_attendancereport'),(55,'Can delete attendance report',14,'delete_attendancereport'),(56,'Can view attendance report',14,'view_attendancereport'),(57,'Can add employee shift',15,'add_employeeshift'),(58,'Can change employee shift',15,'change_employeeshift'),(59,'Can delete employee shift',15,'delete_employeeshift'),(60,'Can view employee shift',15,'view_employeeshift'),(61,'Can add attendance',16,'add_attendance'),(62,'Can change attendance',16,'change_attendance'),(63,'Can delete attendance',16,'delete_attendance'),(64,'Can view attendance',16,'view_attendance');
/*!40000 ALTER TABLE `auth_permission` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_user`
--

DROP TABLE IF EXISTS `auth_user`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user` (
  `id` int NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) NOT NULL,
  `first_name` varchar(150) NOT NULL,
  `last_name` varchar(150) NOT NULL,
  `email` varchar(254) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_user`
--

LOCK TABLES `auth_user` WRITE;
/*!40000 ALTER TABLE `auth_user` DISABLE KEYS */;
INSERT INTO `auth_user` VALUES (1,'pbkdf2_sha256$600000$Z8hVUVYw7iODIN7n6V50Zj$zktG7hsbG3yClA47WbNrXX2n9DtckV3J4NaCUeXcFz8=','2026-12-24 16:26:02.240275',1,'Pranav.pwr','','','',1,1,'2026-12-22 10:44:18.046231');
/*!40000 ALTER TABLE `auth_user` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_user_groups`
--

DROP TABLE IF EXISTS `auth_user_groups`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user_groups` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `group_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_groups_user_id_group_id_94350c0c_uniq` (`user_id`,`group_id`),
  KEY `auth_user_groups_group_id_97559544_fk_auth_group_id` (`group_id`),
  CONSTRAINT `auth_user_groups_group_id_97559544_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`),
  CONSTRAINT `auth_user_groups_user_id_6a12ed8b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_user_groups`
--

LOCK TABLES `auth_user_groups` WRITE;
/*!40000 ALTER TABLE `auth_user_groups` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_user_groups` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_user_user_permissions`
--

DROP TABLE IF EXISTS `auth_user_user_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user_user_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq` (`user_id`,`permission_id`),
  KEY `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_user_user_permissions`
--

LOCK TABLES `auth_user_user_permissions` WRITE;
/*!40000 ALTER TABLE `auth_user_user_permissions` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_user_user_permissions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_admin_log`
--

DROP TABLE IF EXISTS `django_admin_log`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_admin_log` (
  `id` int NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint unsigned NOT NULL,
  `change_message` longtext NOT NULL,
  `content_type_id` int DEFAULT NULL,
  `user_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_auth_user_id` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`),
  CONSTRAINT `django_admin_log_chk_1` CHECK ((`action_flag` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=24 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_admin_log`
--

LOCK TABLES `django_admin_log` WRITE;
/*!40000 ALTER TABLE `django_admin_log` DISABLE KEYS */;
INSERT INTO `django_admin_log` VALUES (1,'2026-12-22 12:14:22.047315','1','Engineering',1,'[{\"added\": {}}]',7,1),(2,'2026-12-22 12:14:49.863521','2','Human Resources',1,'[{\"added\": {}}]',7,1),(3,'2026-12-22 12:15:15.544368','3','Sales',1,'[{\"added\": {}}]',7,1),(4,'2026-12-22 12:16:55.742823','1','Morning (09:00:00 - 17:00:00)',1,'[{\"added\": {}}]',11,1),(5,'2026-12-22 12:17:27.475268','2','Evening (14:00:00 - 22:00:00)',1,'[{\"added\": {}}]',11,1),(6,'2026-12-22 12:18:01.630252','3','Night (22:00:00 - 06:00:00)',1,'[{\"added\": {}}]',11,1),(7,'2026-12-22 12:18:40.213537','1','Casual Leave',1,'[{\"added\": {}}]',10,1),(8,'2026-12-22 12:19:31.751118','2','Sick Leave',1,'[{\"added\": {}}]',10,1),(9,'2026-12-22 12:19:48.681382','3','Unpaid Leave',1,'[{\"added\": {}}]',10,1),(10,'2026-12-22 12:23:17.484274','2','PranavPawar',1,'[{\"added\": {}}]',4,1),(11,'2026-12-22 12:23:43.901664','2','PranavPawar',2,'[{\"changed\": {\"fields\": [\"First name\", \"Last name\"]}}]',4,1),(12,'2026-12-22 12:25:33.456299','2','PranavPawar',2,'[{\"changed\": {\"fields\": [\"Email address\"]}}]',4,1),(13,'2026-12-22 12:47:26.326491','3','priya.patil',1,'[{\"added\": {}}]',4,1),(14,'2026-12-22 12:48:22.276141','4','amit.kulkarni',1,'[{\"added\": {}}]',4,1),(15,'2026-12-22 12:49:30.023532','4','amit.kulkarni',2,'[{\"changed\": {\"fields\": [\"First name\", \"Last name\", \"Email address\"]}}]',4,1),(16,'2026-12-22 12:50:05.253989','3','priya.patil',2,'[{\"changed\": {\"fields\": [\"First name\", \"Last name\", \"Email address\"]}}]',4,1),(17,'2026-12-22 12:51:46.254952','1','Priya Patil (EMP002)',1,'[{\"added\": {}}]',8,1),(18,'2026-12-22 12:53:14.523987','2','Amit Kulkarni (EMP003)',1,'[{\"added\": {}}]',8,1),(19,'2026-12-22 13:01:10.672649','3','Pranav Pawar (EM001)',1,'[{\"added\": {}}]',8,1),(20,'2026-12-22 13:01:33.328887','3','Pranav Pawar (EMP001)',2,'[{\"changed\": {\"fields\": [\"Employee id\"]}}]',8,1),(21,'2026-12-22 13:02:02.347609','1','EmployeeShift object (1)',1,'[{\"added\": {}}]',15,1),(22,'2026-12-22 13:02:26.895275','2','EmployeeShift object (2)',1,'[{\"added\": {}}]',15,1),(23,'2026-12-22 13:02:37.597170','3','EmployeeShift object (3)',1,'[{\"added\": {}}]',15,1);
/*!40000 ALTER TABLE `django_admin_log` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_content_type`
--

DROP TABLE IF EXISTS `django_content_type`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_content_type` (
  `id` int NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB AUTO_INCREMENT=17 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_content_type`
--

LOCK TABLES `django_content_type` WRITE;
/*!40000 ALTER TABLE `django_content_type` DISABLE KEYS */;
INSERT INTO `django_content_type` VALUES (1,'admin','logentry'),(16,'attendance_app','attendance'),(14,'attendance_app','attendancereport'),(7,'attendance_app','department'),(8,'attendance_app','employee'),(15,'attendance_app','employeeshift'),(9,'attendance_app','holiday'),(13,'attendance_app','leaverequest'),(10,'attendance_app','leavetype'),(12,'attendance_app','notification'),(11,'attendance_app','shift'),(3,'auth','group'),(2,'auth','permission'),(4,'auth','user'),(5,'contenttypes','contenttype'),(6,'sessions','session');
/*!40000 ALTER TABLE `django_content_type` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_migrations`
--

DROP TABLE IF EXISTS `django_migrations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_migrations` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=20 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_migrations`
--

LOCK TABLES `django_migrations` WRITE;
/*!40000 ALTER TABLE `django_migrations` DISABLE KEYS */;
INSERT INTO `django_migrations` VALUES (1,'contenttypes','0001_initial','2026-12-22 10:38:37.673911'),(2,'auth','0001_initial','2026-12-22 10:38:38.867055'),(3,'admin','0001_initial','2026-12-22 10:38:39.133252'),(4,'admin','0002_logentry_remove_auto_add','2026-12-22 10:38:39.146253'),(5,'admin','0003_logentry_add_action_flag_choices','2026-12-22 10:38:39.162642'),(6,'attendance_app','0001_initial','2026-12-22 10:38:41.191267'),(7,'contenttypes','0002_remove_content_type_name','2026-12-22 10:38:41.437704'),(8,'auth','0002_alter_permission_name_max_length','2026-12-22 10:38:41.576115'),(9,'auth','0003_alter_user_email_max_length','2026-12-22 10:38:41.627139'),(10,'auth','0004_alter_user_username_opts','2026-12-22 10:38:41.648128'),(11,'auth','0005_alter_user_last_login_null','2026-12-22 10:38:41.779220'),(12,'auth','0006_require_contenttypes_0002','2026-12-22 10:38:41.788707'),(13,'auth','0007_alter_validators_add_error_messages','2026-12-22 10:38:41.812404'),(14,'auth','0008_alter_user_username_max_length','2026-12-22 10:38:41.962832'),(15,'auth','0009_alter_user_last_name_max_length','2026-12-22 10:38:42.113057'),(16,'auth','0010_alter_group_name_max_length','2026-12-22 10:38:42.166669'),(17,'auth','0011_update_proxy_permissions','2026-12-22 10:38:42.191568'),(18,'auth','0012_alter_user_first_name_max_length','2026-12-22 10:38:42.345143'),(19,'sessions','0001_initial','2026-12-22 10:38:42.431132');
/*!40000 ALTER TABLE `django_migrations` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_session`
--

DROP TABLE IF EXISTS `django_session`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_session`
--

LOCK TABLES `django_session` WRITE;
/*!40000 ALTER TABLE `django_session` DISABLE KEYS */;
INSERT INTO `django_session` VALUES ('keyhjtxn5avpurjo9ftpngjd22p7xnq9','.eJxVjDEOwjAMRe-SGUVxUBvDyM4ZIsd2SAElUtNOiLtDpQ6w_vfef5lI61Li2nWOk5izAXP43RLxQ-sG5E711iy3usxTsptid9rttYk-L7v7d1Col2-NSYeUsmOV0TORZgiKgbzLx4TEOQMJAgQClnDyiKIewY0gjAOCeX8AKQk46w:1xgldi:L1PJLJq9i8zxWYHXdcQJHHXU-ijtAbLgKH2e0v7XCZc','2027-01-07 16:26:02.250221');
/*!40000 ALTER TABLE `django_session` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-25 12:11:14
