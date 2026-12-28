import { CourseMenu, CourseSidebar } from "@/components/CourseNav";

export default function CourseLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <div className="course">
      <CourseSidebar />
      <div className="course-main">
        <CourseMenu />
        {children}
      </div>
    </div>
  );
}
