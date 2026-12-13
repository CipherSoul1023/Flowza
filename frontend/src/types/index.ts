export type UserRole = "OWNER" | "MANAGER" | "STAFF" | "TENANT" | "CONTRACTOR";

export type RequestStatus =
  | "DRAFT" | "SUBMITTED" | "TRIAGED" | "DISPATCHING"
  | "ASSIGNED" | "IN_PROGRESS" | "COMPLETED" | "CLOSED"
  | "CANCELLED" | "ESCALATED";

export type RequestCategory =
  | "PLUMBING" | "ELECTRICAL" | "HVAC" | "STRUCTURAL"
  | "APPLIANCE" | "PEST" | "CLEANING" | "SECURITY" | "OTHER";

export type RequestPriority = "LOW" | "MEDIUM" | "HIGH" | "EMERGENCY";

export type JobStatus =
  | "DISPATCHING" | "ASSIGNED" | "IN_PROGRESS"
  | "COMPLETED" | "CANCELLED" | "ESCALATED";

export type OfferStatus = "PENDING" | "ACCEPTED" | "DECLINED" | "EXPIRED" | "CANCELLED";

export interface Organization {
  id: string;
  name: string;
  slug: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  org_id: string;
}

export interface Property {
  id: string;
  name: string;
  address: string;
  city: string;
}

export interface Unit {
  id: string;
  unit_number: string;
  floor?: number;
  is_occupied: boolean;
  property: Property;
}

export interface MaintenanceRequest {
  id: string;
  title: string;
  description: string;
  category: RequestCategory;
  priority: RequestPriority;
  status: RequestStatus;
  photos: string[];
  created_at: string;
  updated_at: string;
  unit: Unit;
}

export interface JobOffer {
  id: string;
  status: OfferStatus;
  sent_at: string;
  expires_at: string;
  job: {
    id: string;
    request: MaintenanceRequest;
  };
}

export interface Notification {
  id: string;
  type: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}
