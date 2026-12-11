defmodule Outreach.ActivityAgent do
  use Spectre.Agent, stack: Outreach.AI, server: Outreach.Server

  activity(Outreach.Activity,
    as: :outreach,
    governed: [{{:activity_mount, :outreach}, :kinetic, :send_email}, :send_notice, :save_report]
  )
end
