# AEGIS LENS - User Manual

## Table of Contents

1. [Getting Started](#getting-started)
2. [For HR Managers](#for-hr-managers)
3. [For Candidates](#for-candidates)
4. [Understanding the Dashboard](#understanding-the-dashboard)
5. [Understanding Trust Score](#understanding-trust-score)
6. [Generating Reports](#generating-reports)
7. [Troubleshooting](#troubleshooting)
8. [FAQ](#faq)

---

## Getting Started

AEGIS LENS is an AI-powered HR intelligence platform that uses advanced behavioral analysis to assess candidate authenticity during video interviews. The system analyzes facial expressions, voice patterns, and speech content to generate a comprehensive trust score.

### System Overview

The platform consists of:
- **HR Dashboard**: Interface for HR managers to create interviews and view results
- **Candidate UI**: Interface for candidates to join and participate in interviews
- **AI Agents**: Chronos (physics), Echo (audio), Iris (facial), Lipsync (synchronization)
- **Orchestrator**: Coordinates agent analysis and generates trust scores
- **Signaling Server**: Enables real-time WebRTC video communication

### Access URLs

| Service | URL | Port |
|---------|-----|------|
| HR Dashboard | http://localhost:3003 | 3003 |
| Candidate UI | http://localhost:3002 | 3002 |
| Agents API | http://localhost:8081 | 8081 |
| Orchestrator API | http://localhost:8082 | 8082 |

---

## For HR Managers

### Creating an Interview Session

#### Step 1: Access the HR Dashboard

1. Open your web browser
2. Navigate to: `http://localhost:3003`
3. Log in with your credentials (if configured)

#### Step 2: Create New Interview

1. Click the **"Create Interview"** button on the dashboard
2. Fill in the interview details:

**Interview Information:**
- **Position Title**: e.g., "Senior Software Engineer"
- **Department**: e.g., "Engineering"
- **Interview Type**: Select from:
  - Technical Interview
  - Behavioral Interview
  - Combined Interview
- **Duration**: Set interview length (default: 60 minutes)
- **Date & Time**: Select preferred interview date and time

**Candidate Information:**
- **Candidate Name**: Full name of the candidate
- **Candidate Email**: Email address for invitation
- **Resume**: Upload candidate's resume (PDF format)
- **LinkedIn Profile**: Optional LinkedIn profile URL

**Position Requirements:**
- **Required Skills**: List key skills (e.g., Python, Machine Learning)
- **Experience Level**: Select years of experience required
- **Minimum Trust Score**: Set threshold (recommended: 0.75)

3. Click **"Create Session"** to generate the interview

#### Step 3: Invite Candidate

1. After creating the session, you'll receive a unique session ID
2. The system automatically sends an email invitation to the candidate
3. The email contains:
   - Session ID
   - Interview link: `http://localhost:3002/join/{session_id}`
   - Technical requirements
   - Preparation instructions

**Email Template:**
```
Subject: Interview Invitation - [Position Title]

Dear [Candidate Name],

You have been invited to an interview for the [Position Title] position at [Company Name].

Interview Details:
- Date: [Date]
- Time: [Time]
- Duration: [Duration]
- Interview Link: http://localhost:3002/join/[Session ID]

Technical Requirements:
- Modern web browser (Chrome, Firefox, Safari, Edge)
- Working webcam
- Working microphone
- Stable internet connection (minimum 5 Mbps)

Please join the interview 5 minutes before the scheduled time.

Best regards,
[Your Name]
[Company Name]
```

### Conducting the Interview

#### Step 1: Prepare for the Interview

1. **Test Your Equipment**
   - Ensure your webcam and microphone are working
   - Test your internet connection
   - Close unnecessary applications

2. **Review Candidate Information**
   - Read the candidate's resume
   - Review LinkedIn profile (if provided)
   - Prepare interview questions

3. **Access the Interview Room**
   - Navigate to the HR Dashboard
   - Find the scheduled interview in the "Upcoming Interviews" section
   - Click **"Join Interview"** 5 minutes before the scheduled time

#### Step 2: Start the Interview

1. **Connect Video**
   - Allow browser access to your camera and microphone
   - Wait for the candidate to join
   - Verify video and audio quality

2. **Begin Recording**
   - Click **"Start Recording"** to begin the session
   - Inform the candidate that the interview is being recorded
   - The system will automatically analyze the session in real-time

3. **Conduct the Interview**
   - Ask prepared questions
   - Take notes in the provided notes section
   - Monitor the real-time trust score indicator
   - The system displays live analysis results

#### Step 3: End the Interview

1. **Stop Recording**
   - Click **"End Interview"** when complete
   - The system stops recording and begins final analysis

2. **Review Preliminary Results**
   - View the preliminary trust score
   - Review agent analysis summaries
   - Add interviewer notes

3. **Complete the Session**
   - Click **"Complete Session"** to finalize
   - The system generates the full analysis report
   - Results are saved to the candidate's profile

### Using the Dashboard

#### Dashboard Overview

The HR Dashboard provides:

**Navigation Menu:**
- **Dashboard**: Overview of all interviews
- **Candidates**: Manage candidate profiles
- **Interviews**: Schedule and manage interviews
- **Reports**: View analysis reports
- **Settings**: Configure system settings

**Main Dashboard View:**
- **Upcoming Interviews**: List of scheduled interviews
- **Recent Results**: Latest analysis results
- **Trust Score Trends**: Visual graph of trust scores over time
- **Quick Actions**: Create interview, view reports, etc.

#### Managing Candidates

**View Candidate Profile:**
1. Navigate to **"Candidates"** section
2. Click on a candidate's name
3. View:
   - Personal information
   - Interview history
   - Trust score history
   - Analysis reports
   - Notes and comments

**Add Candidate:**
1. Click **"Add Candidate"**
2. Enter candidate details
3. Upload resume
4. Save profile

**Update Candidate Status:**
1. Open candidate profile
2. Click **"Update Status"**
3. Select status:
   - Pending
   - Active
   - Interview Scheduled
   - Under Review
   - Offer Extended
   - Hired
   - Rejected
4. Add notes if needed
5. Click **"Save"**

#### Viewing Interview Results

**Access Results:**
1. Navigate to **"Interviews"** section
2. Find the completed interview
3. Click **"View Results"**

**Result Overview:**
- **Trust Score**: Overall trust score (0-1)
- **Confidence Level**: Analysis confidence (0-1)
- **Verdict**: Hire, Consider, or Reject
- **Agent Breakdown**: Individual agent scores
- **Risk Factors**: Identified concerns
- **Recommendations**: Suggested next steps

**Detailed Analysis:**
- **Chronos (Physics)**: Temporal patterns analysis
- **Echo (Audio)**: Voice authenticity analysis
- **Iris (Facial)**: Facial expression analysis
- **Lipsync (Synchronization)**: Audio-video sync analysis

### Interpreting Trust Score

The trust score is a composite metric (0-1) indicating the likelihood that a candidate is being authentic during the interview.

**Score Ranges:**

| Score Range | Interpretation | Action |
|-------------|----------------|--------|
| 0.85 - 1.0 | High Trust | Proceed with hiring |
| 0.75 - 0.84 | Moderate Trust | Consider with additional review |
| 0.60 - 0.74 | Low Trust | Requires investigation |
| 0.00 - 0.59 | Very Low Trust | Recommend rejection |

**Score Components:**

The trust score is calculated from:
- **Chronos (25%)**: Temporal consistency of speech and behavior
- **Echo (25%)**: Audio authenticity and voice patterns
- **Iris (25%)**: Facial expression consistency
- **Lipsync (25%)**: Audio-video synchronization
- **Intelligence Bonus (+5%)**: Verified external data

**Risk Factors:**

The system identifies potential risk factors:
- **Audio Anomalies**: Unusual voice patterns
- **Facial Inconsistencies**: Mismatched expressions
- **Temporal Irregularities**: Unnatural timing patterns
- **Sync Issues**: Poor audio-video synchronization

**Recommendations:**

Based on the trust score and analysis, the system provides:
- **Next Steps**: Recommended actions
- **Risk Mitigation**: How to address concerns
- **Additional Verification**: Suggested checks

### Generating Reports

#### Generate Individual Report

1. Navigate to **"Interviews"** section
2. Find the completed interview
3. Click **"View Results"**
4. Click **"Generate Report"**
5. Select report format:
   - PDF
   - HTML
   - JSON (for API integration)
6. Click **"Download"**

#### Generate Batch Reports

1. Navigate to **"Reports"** section
2. Click **"Batch Report"**
3. Select filters:
   - Date range
   - Position
   - Department
   - Trust score range
4. Click **"Generate"**
5. Download the combined report

#### Report Contents

Each report includes:
- **Executive Summary**: High-level overview
- **Candidate Profile**: Background information
- **Interview Details**: Session metadata
- **Trust Score Analysis**: Score breakdown
- **Agent Results**: Detailed agent analysis
- **Risk Assessment**: Identified risks
- **Recommendations**: Actionable insights
- **Interviewer Notes**: Manual observations

---

## For Candidates

### Joining an Interview

#### Step 1: Receive Invitation

You will receive an email invitation with:
- Interview date and time
- Interview link
- Session ID
- Technical requirements

#### Step 2: Prepare for the Interview

**Technical Requirements:**
- **Browser**: Chrome, Firefox, Safari, or Edge (latest version)
- **Webcam**: HD webcam (720p or higher)
- **Microphone**: Built-in or external microphone
- **Internet**: Stable connection (minimum 5 Mbps upload/download)
- **Lighting**: Well-lit environment
- **Background**: Neutral, professional background

**Preparation Checklist:**
- [ ] Test webcam and microphone
- [ ] Check internet speed
- [ ] Ensure browser is updated
- [ ] Find a quiet, well-lit space
- [ ] Close unnecessary applications
- [ ] Have resume available
- [ ] Prepare interview questions

#### Step 3: Join the Interview

1. **Access the Interview Link**
   - Click the interview link from your email
   - Or navigate to: `http://localhost:3002/join/{session_id}`
   - Enter your session ID if prompted

2. **Grant Permissions**
   - Allow browser access to your camera
   - Allow browser access to your microphone
   - Verify video and audio in the preview

3. **Wait for the Interviewer**
   - You'll see a waiting screen
   - The interviewer will join shortly
   - Ensure you're visible and audible

### During the Interview

#### What to Expect

**Interview Format:**
- Video interview via WebRTC
- Real-time analysis of your responses
- Technical and behavioral questions
- Duration: 30-60 minutes (as scheduled)

**Analysis Process:**
- The system analyzes your facial expressions
- Voice patterns are monitored for authenticity
- Temporal patterns in speech are measured
- Audio-video synchronization is checked

**Best Practices:**
- Be yourself and answer honestly
- Maintain eye contact with the camera
- Speak clearly and at a natural pace
- Take time to think before answering
- Ask clarifying questions if needed

#### Interview Interface

**Screen Layout:**
- **Main Video**: Your video feed
- **Interviewer Video**: Interviewer's video feed (when present)
- **Status Indicator**: Shows recording status
- **Time Remaining**: Interview countdown timer
- **Chat Panel**: Text chat with interviewer (optional)

**Controls:**
- **Mute/Unmute**: Toggle microphone
- **Camera On/Off**: Toggle camera
- **End Call**: Leave the interview (use only if necessary)

### After the Interview

#### What Happens Next

1. **Analysis Processing**
   - The system processes the interview data
   - AI agents analyze various aspects
   - Trust score is calculated

2. **HR Review**
   - HR manager reviews the results
   - Additional verification may be requested
   - Decision is made based on analysis

3. **Follow-up**
   - You'll be contacted with the decision
   - Feedback may be provided
   - Next steps will be communicated

#### Privacy and Data

**Your Data:**
- Video and audio are stored securely
- Analysis data is encrypted
- Only authorized personnel can access results
- Data is retained according to company policy

**Your Rights:**
- Request access to your data
- Request deletion of your data
- Opt-out of analysis (if permitted)
- File a complaint about data handling

---

## Understanding the Dashboard

### Dashboard Layout

The HR Dashboard is organized into several key sections:

#### Header

- **Logo**: AEGIS LENS branding
- **Navigation**: Main menu items
- **User Profile**: Account settings and logout
- **Notifications**: Alerts and updates

#### Sidebar

- **Dashboard**: Main overview
- **Candidates**: Candidate management
- **Interviews**: Interview scheduling and management
- **Reports**: Analysis reports
- **Settings**: System configuration

#### Main Content Area

Dynamic content based on selected section:
- **Dashboard View**: Overview cards and charts
- **Candidate List**: Table of candidates with filters
- **Interview Calendar**: Calendar view of interviews
- **Report Viewer**: Report display and export

### Key Features

#### Real-time Monitoring

- Live interview sessions
- Real-time trust score updates
- System health indicators
- Active user count

#### Analytics and Insights

- Trust score trends over time
- Agent performance metrics
- Interview completion rates
- Risk factor distribution

#### Search and Filter

- Search candidates by name/email
- Filter interviews by date/status
- Filter reports by score range
- Advanced search options

---

## Understanding Trust Score

### What is Trust Score?

The trust score is a quantitative measure (0-1) of how authentic a candidate appears during an interview. It's calculated using multiple AI agents analyzing different aspects of behavior.

### How It's Calculated

**Agent Contributions:**

| Agent | Weight | What It Analyzes |
|-------|--------|------------------|
| Chronos | 25% | Temporal patterns, speech rhythm, pause consistency |
| Echo | 25% | Audio authenticity, voice patterns, spectral analysis |
| Iris | 25% | Facial expressions, eye contact, blink patterns |
| Lipsync | 25% | Audio-video synchronization accuracy |
| Intelligence | +5% | Verified external data (LinkedIn, resume) |

**Calculation Formula:**
```
Trust Score = (Chronos × 0.25) + (Echo × 0.25) + (Iris × 0.25) + (Lipsync × 0.25) + Intelligence Bonus
```

### Interpreting Scores

**High Trust (0.85 - 1.0):**
- Candidate appears authentic
- Consistent behavior patterns
- Low risk factors
- Recommended for hiring

**Moderate Trust (0.75 - 0.84):**
- Generally authentic with minor concerns
- Some inconsistencies detected
- Requires additional review
- Consider with caution

**Low Trust (0.60 - 0.74):**
- Significant inconsistencies
- Multiple risk factors
- Needs investigation
- Not recommended without verification

**Very Low Trust (0.00 - 0.59):**
- High likelihood of inauthenticity
- Severe behavioral anomalies
- Recommend rejection

### Factors That Affect Score

**Positive Factors:**
- Natural speech patterns
- Consistent facial expressions
- Good eye contact
- Appropriate pause timing
- Verified background information

**Negative Factors:**
- Unnatural speech rhythm
- Inconsistent expressions
- Poor eye contact
- Excessive or insufficient blinking
- Audio-video sync issues
- Unverified claims

### Limitations

**What the Score Doesn't Measure:**
- Technical skills
- Cultural fit
- Personality traits
- Job-specific knowledge
- Soft skills

**When to Use Caution:**
- Candidates with speech impediments
- Non-native speakers
- Candidates with disabilities
- Poor internet connection
- Suboptimal lighting conditions

---

## Generating Reports

### Report Types

#### Individual Interview Report

**Purpose:** Detailed analysis of a single interview session

**Contents:**
- Candidate information
- Interview metadata
- Trust score and confidence
- Agent breakdown
- Risk factors
- Recommendations
- Interviewer notes

**Use Cases:**
- Hiring decision support
- Candidate evaluation
- Documentation for HR records
- Legal compliance

#### Candidate Summary Report

**Purpose:** Overview of all interviews for a candidate

**Contents:**
- Candidate profile
- Interview history
- Trust score trends
- Comparative analysis
- Overall assessment

**Use Cases:**
- Long-term candidate tracking
- Re-interview evaluation
- Performance comparison

#### Batch Analysis Report

**Purpose:** Aggregate analysis of multiple interviews

**Contents:**
- Summary statistics
- Score distributions
- Common risk factors
- Trend analysis
- Departmental comparisons

**Use Cases:**
- Hiring process optimization
- Quality assurance
- Strategic planning
- Executive reporting

### Export Options

**Formats:**
- **PDF**: Printable, shareable document
- **HTML**: Interactive web format
- **JSON**: Machine-readable for API integration
- **CSV**: Spreadsheet-compatible data

**Delivery Methods:**
- Download directly
- Email attachment
- API webhook
- Scheduled delivery

### Custom Reports

**Customization Options:**
- Select specific data points
- Choose time ranges
- Apply filters
- Add custom branding
- Include/exclude sections

**Creating Custom Reports:**
1. Navigate to **"Reports"** section
2. Click **"Custom Report"**
3. Select data sources
4. Apply filters
5. Choose format
6. Generate and download

---

## Troubleshooting

### For HR Managers

#### Dashboard Issues

**Problem:** Dashboard not loading
- **Solution:** 
  - Clear browser cache
  - Try a different browser
  - Check internet connection
  - Verify service status

**Problem:** Cannot create interview
- **Solution:**
  - Verify all required fields are filled
  - Check candidate email format
  - Ensure resume is valid PDF
  - Try refreshing the page

**Problem:** Interview results not showing
- **Solution:**
  - Wait for analysis to complete (may take 5-10 minutes)
  - Refresh the page
  - Check if interview was properly ended
  - Contact support if issue persists

#### Video/Audio Issues

**Problem:** Poor video quality
- **Solution:**
  - Check webcam resolution
  - Ensure adequate lighting
  - Close other applications using bandwidth
  - Test internet speed

**Problem:** No audio
- **Solution:**
  - Check microphone permissions
  - Verify microphone is not muted
  - Test microphone in system settings
  - Try a different microphone

#### Analysis Issues

**Problem:** Trust score seems incorrect
- **Solution:**
  - Review individual agent scores
  - Check for technical issues during interview
  - Consider environmental factors
  - Request re-analysis if needed

### For Candidates

#### Connection Issues

**Problem:** Cannot join interview
- **Solution:**
  - Verify session ID is correct
  - Check internet connection
  - Try a different browser
  - Ensure browser is updated
  - Disable VPN if using

**Problem:** Video not working
- **Solution:**
  - Allow camera permissions in browser
  - Check if another app is using the camera
  - Verify webcam is connected
  - Try a different browser

**Problem:** Audio not working
- **Solution:**
  - Allow microphone permissions in browser
  - Check microphone is not muted
  - Verify microphone is connected
  - Test microphone in system settings

#### Performance Issues

**Problem:** Laggy video
- **Solution:**
  - Close other applications
  - Improve internet connection
  - Reduce video quality if available
  - Move closer to Wi-Fi router

**Problem:** Connection drops
- **Solution:**
  - Check internet stability
  - Use wired connection if possible
  - Restart router if needed
  - Contact interviewer to reschedule

---

## FAQ

### General Questions

**Q: What is AEGIS LENS?**
A: AEGIS LENS is an AI-powered HR intelligence platform that uses behavioral analysis to assess candidate authenticity during video interviews.

**Q: How does the trust score work?**
A: The trust score is calculated using four AI agents (Chronos, Echo, Iris, Lipsync) that analyze temporal patterns, audio authenticity, facial expressions, and audio-video synchronization.

**Q: Is the system GDPR compliant?**
A: Yes, AEGIS LENS is designed to be GDPR compliant with proper data handling, encryption, and user rights management.

### For HR Managers

**Q: How accurate is the trust score?**
A: The trust score has a confidence level (0-1) indicating the reliability of the analysis. Higher confidence means more reliable results.

**Q: Can I override the system's recommendation?**
A: Yes, the trust score is a decision support tool. HR managers make the final hiring decision.

**Q: How long does analysis take?**
A: Analysis typically completes within 5-10 minutes after the interview ends.

**Q: Can I re-analyze an interview?**
A: Yes, you can request re-analysis if technical issues occurred during the original interview.

**Q: What if a candidate has a disability?**
A: The system should be used with caution for candidates with disabilities. Consider individual circumstances and use the score as one factor among many.

### For Candidates

**Q: What data is collected during the interview?**
A: Video and audio data are collected for analysis. This data is encrypted and stored securely.

**Q: Can I opt out of the analysis?**
A: This depends on the company's policy. Contact the hiring company to discuss alternatives.

**Q: Will the analysis affect my chances?**
A: The analysis is one factor in the hiring decision. Your skills, experience, and interview performance are also important.

**Q: How can I improve my trust score?**
A: Be yourself, answer honestly, maintain good eye contact, speak naturally, and ensure good technical setup.

**Q: Can I see my analysis results?**
A: This depends on the company's policy. Some companies share results with candidates, others do not.

### Technical Questions

**Q: What browsers are supported?**
A: Chrome, Firefox, Safari, and Edge (latest versions) are supported.

**Q: What are the minimum system requirements?**
A: HD webcam, microphone, stable internet (5 Mbps+), and a modern browser.

**Q: Is the system mobile-friendly?**
A: While the system can work on tablets, a desktop or laptop computer is recommended for best results.

**Q: What if my internet connection is unstable?**
A: An unstable connection may affect video quality and analysis accuracy. Consider rescheduling if connection issues persist.

### Privacy and Security

**Q: How is my data protected?**
A: All data is encrypted at rest and in transit. Access is restricted to authorized personnel only.

**Q: How long is data retained?**
A: Data retention policies vary by company. Contact the hiring company for their specific policy.

**Q: Can I request deletion of my data?**
A: Yes, you can request data deletion under GDPR and similar regulations.

**Q: Who has access to my interview data?**
A: Only authorized HR personnel and system administrators have access to interview data.

---

## Support

For additional support:
- **Email**: support@aegislens.ai
- **Documentation**: [GitHub Repository](https://github.com/Lucieran-Raven/aegis-lens)
- **Issues**: [GitHub Issues](https://github.com/Lucieran-Raven/aegis-lens/issues)

---

**Version:** 1.0.0  
**Last Updated:** 2024-01-01  
**Document Status:** Complete
