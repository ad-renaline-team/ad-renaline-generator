export const API_CONFIG = {
    createJob: () => "/jobs/create",
    getJobStatus: (job_id: string) => `/jobs/jobs/${job_id}/status`,
    getFile: (job_id: string) => `/jobs/jobs/${job_id}/download`,
}