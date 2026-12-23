-- Campusly database schema (SQLite)
-- Generated from the Django models. The application creates these tables itself with:
--     python manage.py migrate
-- This file is provided for documentation, ER diagram tools and manual database setup.

PRAGMA foreign_keys = ON;

CREATE TABLE "accounts_notification" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "subject" varchar(150) NOT NULL, "message" text NOT NULL, "created_at" datetime NOT NULL, "is_read" bool NOT NULL, "email_sent" bool NOT NULL, "user_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "accounts_user" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "password" varchar(128) NOT NULL, "last_login" datetime NULL, "is_superuser" bool NOT NULL, "first_name" varchar(150) NOT NULL, "last_name" varchar(150) NOT NULL, "is_staff" bool NOT NULL, "is_active" bool NOT NULL, "date_joined" datetime NOT NULL, "email" varchar(254) NOT NULL UNIQUE, "name" varchar(100) NOT NULL, "role" varchar(10) NOT NULL, "phone" varchar(15) NOT NULL, "roll_no" varchar(20) NOT NULL, "department" varchar(60) NOT NULL);

CREATE TABLE "accounts_user_groups" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "user_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "group_id" integer NOT NULL REFERENCES "auth_group" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "accounts_user_user_permissions" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "user_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "permission_id" integer NOT NULL REFERENCES "auth_permission" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "clubs_announcement" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "title" varchar(120) NOT NULL, "message" text NOT NULL, "posted_on" datetime NOT NULL, "posted_by_id" bigint NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "club_id" bigint NOT NULL REFERENCES "clubs_club" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "clubs_club" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(80) NOT NULL UNIQUE, "description" text NOT NULL, "status" varchar(10) NOT NULL, "created_at" datetime NOT NULL, "leader_id" bigint NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "clubs_membership" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "status" varchar(10) NOT NULL, "requested_on" datetime NOT NULL, "club_id" bigint NOT NULL REFERENCES "clubs_club" ("id") DEFERRABLE INITIALLY DEFERRED, "user_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "django_session" ("session_key" varchar(40) NOT NULL PRIMARY KEY, "session_data" text NOT NULL, "expire_date" datetime NOT NULL);

CREATE TABLE "events_attendance" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "marked_at" datetime NOT NULL, "marked_by_id" bigint NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "registration_id" bigint NOT NULL UNIQUE REFERENCES "events_registration" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "events_event" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "title" varchar(120) NOT NULL, "description" text NOT NULL, "venue" varchar(120) NOT NULL, "date" date NOT NULL, "time" time NOT NULL, "category" varchar(20) NOT NULL, "max_participants" integer unsigned NOT NULL CHECK ("max_participants" >= 0), "registration_deadline" datetime NOT NULL, "image" varchar(100) NOT NULL, "created_at" datetime NOT NULL, "club_id" bigint NULL REFERENCES "clubs_club" ("id") DEFERRABLE INITIALLY DEFERRED, "created_by_id" bigint NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "events_feedback" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "rating" smallint unsigned NOT NULL CHECK ("rating" >= 0), "comments" text NOT NULL, "submitted_on" datetime NOT NULL, "attendance_id" bigint NOT NULL UNIQUE REFERENCES "events_attendance" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "events_registration" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "token" char(32) NOT NULL UNIQUE, "status" varchar(10) NOT NULL, "registered_on" datetime NOT NULL, "event_id" bigint NOT NULL REFERENCES "events_event" ("id") DEFERRABLE INITIALLY DEFERRED, "user_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE INDEX "accounts_notification_user_id_30e6cfc5" ON "accounts_notification" ("user_id");

CREATE INDEX "accounts_user_groups_group_id_bd11a704" ON "accounts_user_groups" ("group_id");

CREATE INDEX "accounts_user_groups_user_id_52b62117" ON "accounts_user_groups" ("user_id");

CREATE UNIQUE INDEX "accounts_user_groups_user_id_group_id_59c0b32f_uniq" ON "accounts_user_groups" ("user_id", "group_id");

CREATE INDEX "accounts_user_user_permissions_permission_id_113bb443" ON "accounts_user_user_permissions" ("permission_id");

CREATE INDEX "accounts_user_user_permissions_user_id_e4f0a161" ON "accounts_user_user_permissions" ("user_id");

CREATE UNIQUE INDEX "accounts_user_user_permissions_user_id_permission_id_2ab516c2_uniq" ON "accounts_user_user_permissions" ("user_id", "permission_id");

CREATE INDEX "clubs_announcement_club_id_7954db00" ON "clubs_announcement" ("club_id");

CREATE INDEX "clubs_announcement_posted_by_id_d6c4c977" ON "clubs_announcement" ("posted_by_id");

CREATE INDEX "clubs_club_leader_id_ae089bf9" ON "clubs_club" ("leader_id");

CREATE INDEX "clubs_membership_club_id_97a3b9ae" ON "clubs_membership" ("club_id");

CREATE INDEX "clubs_membership_user_id_801d8bab" ON "clubs_membership" ("user_id");

CREATE UNIQUE INDEX "clubs_membership_user_id_club_id_6a2e8481_uniq" ON "clubs_membership" ("user_id", "club_id");

CREATE INDEX "django_session_expire_date_a5c62663" ON "django_session" ("expire_date");

CREATE INDEX "events_attendance_marked_by_id_3ebacab5" ON "events_attendance" ("marked_by_id");

CREATE INDEX "events_event_club_id_bffc1900" ON "events_event" ("club_id");

CREATE INDEX "events_event_created_by_id_2c28ea90" ON "events_event" ("created_by_id");

CREATE INDEX "events_registration_event_id_75b6f198" ON "events_registration" ("event_id");

CREATE INDEX "events_registration_user_id_2a61b516" ON "events_registration" ("user_id");

CREATE UNIQUE INDEX "events_registration_user_id_event_id_9326f1a0_uniq" ON "events_registration" ("user_id", "event_id");

-- Notes
-- accounts_user      : one table for Student / Club Leader / Administrator (column role)
-- clubs_membership   : UNIQUE(user, club)  -> a student can request a club only once
-- events_registration: UNIQUE(user, event) -> one registration per student per event; token = QR code content
-- events_attendance  : one-to-one with registration -> no duplicate attendance
-- events_feedback    : one-to-one with attendance   -> feedback only after attendance, once per event
