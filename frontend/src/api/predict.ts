export type PatientIntake = {
  patient_name: string;
  patient_mrn: string;
  patient_dob: string;
};

export type PredictResponse = {
  label: string;
  probability_cancer: number;
  cancer_subtype: string | null;
  subtype_causes: string | null;
};
