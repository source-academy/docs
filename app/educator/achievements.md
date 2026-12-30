# Achievements

Achievements reward students with XP for reaching goals. A course switches them on in its settings. An **achievement** is what students see; it is earned when all its **goals** are complete.

## The dashboard

Students see the achievements that have been released, and can filter them by whether they are completed. A hidden achievement appears only once a student has earned it.

Staff can also:

- check **View Hidden Achievements** to see everything, whatever its release date or status;
- select a user to see that user's progress;
- set a user's count for a manual goal, and click **Update Goal**.

## Achievement control

Staff create and edit achievements and goals at the address of the dashboard followed by `/control`. The page has three columns: a preview, the achievements and the goals.

### Achievements

An achievement has a title, XP, an ability (Core, Effort, Exploration, Community or Flex), and optionally a release date and a deadline. Without a release date it is released at once, and without a deadline it does not expire. Its view holds the description, images and completion text.

Further settings are:

- **Position**: where it appears on the dashboard. `0` hides it.
- **Prerequisites**: achievements to be completed first.
- **Goals**: what has to be completed. An achievement without goals is never completed.
- **Variable XP**: the XP awarded is the sum of the counts of the goals.

### Goals

A goal has a target count, and is complete when a student's count reaches it. There are two kinds:

- **Manual**: staff set the count on the dashboard.
- **Event**: the count rises by one for each chosen event (**Run Code**, **Error** or **Run Testcase**) between the release date and the deadline. It can be limited to certain hours of the day.

Releasing an achievement does not limit when its goals can be worked on. Give a goal the same release date and deadline if it should count only while the achievement is open.

## Assessments

Each assessment also appears on a student's dashboard as an achievement with the XP it gave, without any set-up. These entries are not shown to staff.
