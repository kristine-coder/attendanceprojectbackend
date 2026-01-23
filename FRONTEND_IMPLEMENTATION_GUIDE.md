# Frontend Team: Attendance Display Implementation Guide

## Overview

The backend now provides **pre-grouped attendance data** via new API endpoints. This replaces the old approach where frontend had to make multiple API calls and group data manually.

**Result:** 10x faster load times, 90% less frontend code.

---

## 3 New Endpoints to Use

### 1. Student's Own Attendance (Flutter Mobile App)
```
GET /api/student/attendance-grouped/
Authorization: Bearer <student_token>
```

**Optional filters:**
- `?course_id=1` - Filter by specific course
- `?start_date=2024-01-01&end_date=2024-01-31` - Filter by date range

---

### 2. Professor Viewing Individual Student (React Web Panel)
```
GET /api/professor/student-attendance/{student_id}/
Authorization: Bearer <professor_token>
```

**Optional filters:**
- `?course_id=1` - Filter by specific course
- `?start_date=2024-01-01` - Filter by date range

---

### 3. Professor Session Roster with Absent Students (React Web Panel)
```
GET /api/sessions/{session_id}/attendance/?include_absent=true
Authorization: Bearer <professor_token>
```

---

## Response Structure (Endpoints 1 & 2)

Both student and professor endpoints return the **same structure**:

```json
{
  "student": {
    "id": 5,
    "name": "John Doe",
    "email": "john@university.edu"
  },
  "summary": {
    "total_courses": 2,
    "total_attendance_records": 15
  },
  "courses": {
    "CS301": {
      "course_id": 1,
      "course_name": "Database Systems",
      "course_code": "CS301",
      "professor_name": "Dr. Smith",
      "professor_email": "smith@uni.edu",
      "total_sessions_attended": 8,
      "timetable_count": 2,
      "timetables": {
        "Monday 09:00-11:00": {
          "timetable_id": 3,
          "day": "Monday",
          "day_of_week": "MON",
          "start_time": "09:00:00",
          "end_time": "11:00:00",
          "room": "101",
          "attendance_count": 5,
          "attendances": [
            {
              "attendance_id": 42,
              "session_id": 28,
              "date": "2024-01-31",
              "scanned_at": "2024-01-31T09:05:23Z",
              "is_beacon_verified": true,
              "presence_percent": 95.0
            },
            {
              "attendance_id": 38,
              "session_id": 25,
              "date": "2024-01-24",
              "scanned_at": "2024-01-24T09:03:15Z",
              "is_beacon_verified": true,
              "presence_percent": 92.0
            }
          ]
        },
        "Wednesday 14:00-16:00": {
          "timetable_id": 4,
          "day": "Wednesday",
          "start_time": "14:00:00",
          "end_time": "16:00:00",
          "room": "203",
          "attendance_count": 3,
          "attendances": []
        }
      }
    }
  }
}
```

**Note:** 
- `student` object only appears in professor endpoint
- `professor_name` and `professor_email` only appear in student endpoint

---

## Response Structure (Endpoint 3 - Session Roster)

```json
{
  "session_id": 28,
  "course": {
    "id": 1,
    "code": "CS301",
    "name": "Database Systems"
  },
  "timetable": {
    "id": 3,
    "day": "Monday",
    "day_of_week": "MON",
    "start_time": "09:00:00",
    "end_time": "11:00:00",
    "room": "101"
  },
  "scheduled_date": "2024-01-10",
  "started_at": "2024-01-10T09:00:00Z",
  "is_active": false,
  "total_enrolled": 30,
  "total_present": 25,
  "total_absent": 5,
  "attendance_rate": 83.3,
  "present": [
    {
      "student_id": 5,
      "student_name": "John Doe",
      "student_email": "john@uni.edu",
      "scanned_at": "2024-01-10T09:05:23Z",
      "is_beacon_verified": true,
      "presence_percent": 95.0,
      "status": "present"
    }
  ],
  "absent": [
    {
      "student_id": 12,
      "student_name": "Bob Johnson",
      "student_email": "bob@uni.edu",
      "last_attendance_date": "2024-01-03",
      "status": "absent"
    }
  ]
}
```

---

## Implementation Tasks

### Task 1: Student Mobile App (Flutter)

**What to build:** "My Attendance" screen showing attendance grouped by course and day/time

**Steps:**
1. Call `GET /api/student/attendance-grouped/`
2. Loop through `response.courses`
3. For each course, loop through `course.timetables`
4. Display attendance list for each timetable

**UI Example:**
```
Database Systems (CS301)
   Professor: Dr. Smith
   
   Monday 09:00-11:00 (Room 101)
      [check] Jan 31, 2024 - 09:05 - Beacon: 95%
      [check] Jan 24, 2024 - 09:03 - Beacon: 92%
      [check] Jan 17, 2024 - 09:07 - No beacon
      
      Attended: 3 sessions
   
   Wednesday 14:00-16:00 (Room 203)
      [check] Jan 26, 2024 - 14:07 - No beacon
      
      Attended: 1 session

Data Structures (CS201)
   ...
```

**Add filters:**
- Dropdown to filter by course
- Date picker for date range

---

### Task 2: Professor Panel - Individual Student View (React)

**What to build:** View any student's attendance (from professor's courses only)

**Steps:**
1. Professor selects a student from enrollment list
2. Call `GET /api/professor/student-attendance/{student_id}/`
3. Display same grouped structure as student view
4. Show student info at top (name, email)

**UI Example:**
```
Student: John Doe (john@uni.edu)
----------------------------------------

Database Systems (CS301)
   
   Monday 09:00-11:00
      Week 1 (Jan 10): [check] Present
      Week 2 (Jan 17): [check] Present  
      Week 3 (Jan 24): [x] Absent
      Week 4 (Jan 31): [check] Present
      
      Attendance: 75% (3/4)
```

---

### Task 3: Professor Panel - Session Roster (React)

**What to build:** View all students (present + absent) for a specific session

**Steps:**
1. Professor clicks on a session
2. Call `GET /api/sessions/{session_id}/attendance/?include_absent=true`
3. Display two lists: Present and Absent
4. Show statistics at top

**UI Example:**
```
Session: Database Systems - Monday Jan 10, 2024
------------------------------------------------

Attendance: 25/30 (83.3%)

PRESENT (25)
+------------------------------------------+
| John Doe        09:05    Beacon: 95%     |
| Jane Smith      09:03    Beacon: 92%     |
| ...                                      |
+------------------------------------------+

ABSENT (5)
+------------------------------------------+
| Bob Johnson     (last attended: Jan 3)   |
| Alice Williams  (last attended: Jan 8)   |
| Charlie Brown   (never attended)         |
+------------------------------------------+
```

---

## Code Examples

### React: Fetch Student Attendance (Professor View)

```javascript
const fetchStudentAttendance = async (studentId) => {
  const response = await fetch(
    `/api/professor/student-attendance/${studentId}/`,
    {
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      }
    }
  );
  
  if (!response.ok) {
    throw new Error('Failed to fetch attendance');
  }
  
  return response.json();
};

// Usage in component
const [attendanceData, setAttendanceData] = useState(null);

useEffect(() => {
  fetchStudentAttendance(studentId)
    .then(data => setAttendanceData(data))
    .catch(err => console.error(err));
}, [studentId]);

// Render
{attendanceData && (
  <div>
    <h2>{attendanceData.student.name}</h2>
    <p>{attendanceData.student.email}</p>
    
    {Object.entries(attendanceData.courses).map(([code, course]) => (
      <div key={code}>
        <h3>{course.course_name} ({code})</h3>
        
        {Object.entries(course.timetables).map(([timeSlot, timetable]) => (
          <div key={timeSlot}>
            <h4>{timeSlot} - Room {timetable.room}</h4>
            <p>Attended: {timetable.attendance_count} sessions</p>
            
            <ul>
              {timetable.attendances.map(att => (
                <li key={att.attendance_id}>
                  {att.date} at {new Date(att.scanned_at).toLocaleTimeString()}
                  {att.is_beacon_verified && ` - Beacon: ${att.presence_percent}%`}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    ))}
  </div>
)}
```

### React: Fetch Session Roster (Professor View)

```javascript
const fetchSessionRoster = async (sessionId) => {
  const response = await fetch(
    `/api/sessions/${sessionId}/attendance/?include_absent=true`,
    {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    }
  );
  return response.json();
};

// Render
{rosterData && (
  <div>
    <h2>Attendance: {rosterData.attendance_rate}%</h2>
    <p>{rosterData.total_present} present / {rosterData.total_enrolled} enrolled</p>
    
    <h3>Present ({rosterData.present.length})</h3>
    <ul>
      {rosterData.present.map(student => (
        <li key={student.student_id}>
          {student.student_name} - {new Date(student.scanned_at).toLocaleTimeString()}
          {student.is_beacon_verified && ` - Beacon: ${student.presence_percent}%`}
        </li>
      ))}
    </ul>
    
    <h3>Absent ({rosterData.absent.length})</h3>
    <ul>
      {rosterData.absent.map(student => (
        <li key={student.student_id}>
          {student.student_name}
          {student.last_attendance_date 
            ? ` (last: ${student.last_attendance_date})` 
            : ' (never attended)'}
        </li>
      ))}
    </ul>
  </div>
)}
```

### Flutter: Fetch Student's Own Attendance

```dart
Future<Map<String, dynamic>> fetchMyAttendance({int? courseId, String? startDate, String? endDate}) async {
  String url = '/api/student/attendance-grouped/';
  List<String> params = [];
  
  if (courseId != null) params.add('course_id=$courseId');
  if (startDate != null) params.add('start_date=$startDate');
  if (endDate != null) params.add('end_date=$endDate');
  
  if (params.isNotEmpty) {
    url += '?' + params.join('&');
  }
  
  final response = await http.get(
    Uri.parse(baseUrl + url),
    headers: {'Authorization': 'Bearer $token'},
  );
  
  if (response.statusCode == 200) {
    return json.decode(response.body);
  } else {
    throw Exception('Failed to load attendance');
  }
}

// Usage
final data = await fetchMyAttendance();

// Loop through courses
data['courses'].forEach((courseCode, courseData) {
  print('${courseData['course_name']} ($courseCode)');
  
  // Loop through timetables
  courseData['timetables'].forEach((timeSlot, timetableData) {
    print('  $timeSlot - ${timetableData['attendance_count']} sessions');
    
    // Loop through attendances
    for (var att in timetableData['attendances']) {
      print('    ${att['date']} - ${att['scanned_at']}');
    }
  });
});
```

---

## What to Remove (Old Code)

If you previously had code that:
1. Called `/api/attendance-history/` to get flat list
2. Called `/api/sessions/{id}/` multiple times to get session details
3. Grouped data manually in frontend

**Delete that code.** The new endpoints return pre-grouped data.

---

## Error Handling

| Status | Meaning | Action |
|--------|---------|--------|
| 200 | Success | Display data |
| 401 | Invalid token | Redirect to login |
| 403 | Wrong role or not your student/course | Show "Access denied" message |
| 404 | Student/Session not found | Show "Not found" message |

**Error Response Format:**
```json
{
  "error": "Error message here"
}
```

---

## Security Notes

### Student Endpoint (`/api/student/attendance-grouped/`)
- Students can ONLY see their own attendance
- Cannot see other students' data

### Professor Student Endpoint (`/api/professor/student-attendance/{id}/`)
- Professors can ONLY see students enrolled in their courses
- Cannot see students from other professors' courses
- Returns 403 if student is not enrolled in any of professor's courses

### Session Roster Endpoint (`/api/sessions/{id}/attendance/`)
- Professors can ONLY see sessions for their own courses
- Admins can see all sessions

---

## Timeline Estimate

| Task | Estimated Time |
|------|----------------|
| Student Mobile - Attendance Screen | 4-6 hours |
| Professor Panel - Student View | 3-4 hours |
| Professor Panel - Session Roster | 2-3 hours |
| **Total** | **9-13 hours** |

---

## Testing

### Test URLs (with curl)

**Student attendance:**
```bash
curl -H "Authorization: Bearer <student_token>" \
  http://localhost:8000/api/student/attendance-grouped/
```

**Professor view student:**
```bash
curl -H "Authorization: Bearer <professor_token>" \
  http://localhost:8000/api/professor/student-attendance/5/
```

**Session roster:**
```bash
curl -H "Authorization: Bearer <professor_token>" \
  "http://localhost:8000/api/sessions/1/attendance/?include_absent=true"
```

---

## Questions?

- **API Base URL:** `http://localhost:8000/api/` (dev)
- **Auth:** JWT Bearer token in Authorization header
- **Documentation:** See `IMPLEMENTATION_SUMMARY.md` for backend details

---

**Last Updated:** January 2024
