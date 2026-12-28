version: int

contexts: [...#Context]

concepts: [...#Concept]

#Context: {
  name: string & =~"^.+$"
  description: string & =~"\\S"
}

#Concept: {
  id: string & =~"^[a-z][a-z0-9-]*(\\.[a-z][a-z0-9-]*)+$"
  term: string & =~"\\S"
  definition: string & =~"\\S"
  context: string & =~"\\S"
  status: "approved" | "provisional" | "deprecated"

  aliases?: [...string]
  deprecated_by?: string
  ambiguous?: bool
  ambiguous_note?: string
  examples?: [...string]
  source?: string
  provenance?: string
  approved_by?: string
  approved_at?: string
  related?: [...string]
  context_map?: [...#Mapping]
}

#Mapping: {
  term: string & =~"\\S"
  context: string & =~"\\S"
  note: string & =~"\\S"
}