// Set 3 - MongoDB setup (run with mongosh; review-verified - no live server here).
// Database: LearningDB. Collections: feedback, activity_log.
//
// 1) Unique index: one feedback document per (learner_id, course_code) -
//    duplicate submissions are rejected by the server instead of app code.
// 2) TTL index: activity_log entries expire automatically `expireAfterSeconds`
//    after `at`, so transient clickstream data cannot grow unbounded.

db = db.getSiblingDB('LearningDB');

db.feedback.createIndex(
  { learner_id: 1, course_code: 1 },
  { unique: true, name: 'uq_feedback_learner_course' }
);

db.activity_log.createIndex(
  { at: 1 },
  { expireAfterSeconds: 7776000, name: 'ttl_activity_log_90d' } // 90 days
);

// Sample feedback document shape written by feedback_store.py:
db.feedback.insertOne({
  learner_id: 1,
  course_code: 'PY-101',
  rating: 5,                       // 1..5
  comment: 'Clear threading module',
  at: new Date()
});

// Sample activity-log document (auto-expires via the TTL index above):
db.activity_log.insertOne({
  learner_id: 1,
  action: 'video.play',
  course_code: 'PY-101',
  at: new Date()
});
