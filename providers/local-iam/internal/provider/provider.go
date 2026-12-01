package provider

import (
	"context"
	"fmt"
	"os"

	"github.com/hashicorp/terraform-plugin-framework/datasource"
	"github.com/hashicorp/terraform-plugin-framework/provider"
	"github.com/hashicorp/terraform-plugin-framework/provider/schema"
	"github.com/hashicorp/terraform-plugin-framework/resource"
	"github.com/hashicorp/terraform-plugin-framework/types"
)

type localProvider struct{}

type providerConfig struct {
	SimulatorPath  types.String `tfsdk:"simulator_path"`
	AllowedTargets types.Set    `tfsdk:"allowed_resource_object_ids"`
	AllowedGroups  types.Set    `tfsdk:"allowed_group_object_ids"`
}

type client struct {
	simulatorPath string
	allowed       map[string]bool
	allowedGroups map[string]bool
}

func New() provider.Provider { return &localProvider{} }

func (p *localProvider) Metadata(_ context.Context, _ provider.MetadataRequest, resp *provider.MetadataResponse) {
	resp.TypeName = "localiam"
	resp.Version = "0.1.0"
}

func (p *localProvider) Schema(_ context.Context, _ provider.SchemaRequest, resp *provider.SchemaResponse) {
	resp.Schema = schema.Schema{Attributes: map[string]schema.Attribute{
		"simulator_path": schema.StringAttribute{Required: true},
		"allowed_resource_object_ids": schema.SetAttribute{
			Required: true, ElementType: types.StringType,
		},
		"allowed_group_object_ids": schema.SetAttribute{
			Optional: true, ElementType: types.StringType,
		},
	}}
}

func (p *localProvider) Configure(ctx context.Context, req provider.ConfigureRequest, resp *provider.ConfigureResponse) {
	var config providerConfig
	resp.Diagnostics.Append(req.Config.Get(ctx, &config)...)
	if resp.Diagnostics.HasError() {
		return
	}
	if config.SimulatorPath.IsUnknown() || config.AllowedTargets.IsUnknown() || config.AllowedGroups.IsUnknown() {
		resp.Diagnostics.AddError("Unknown provider configuration", "The simulator path and target allowlist must be known before planning.")
		return
	}
	var targets []string
	resp.Diagnostics.Append(config.AllowedTargets.ElementsAs(ctx, &targets, false)...)
	if resp.Diagnostics.HasError() {
		return
	}
	if len(targets) == 0 {
		resp.Diagnostics.AddError("Empty target allowlist", "At least one service-principal object ID must be allowed.")
		return
	}
	info, err := os.Stat(config.SimulatorPath.ValueString())
	if err != nil || info.IsDir() {
		resp.Diagnostics.AddError("Invalid simulator path", fmt.Sprintf("Cannot access simulator script %q: %v", config.SimulatorPath.ValueString(), err))
		return
	}
	c := &client{simulatorPath: config.SimulatorPath.ValueString(), allowed: make(map[string]bool), allowedGroups: make(map[string]bool)}
	for _, target := range targets {
		if target == "" {
			resp.Diagnostics.AddError("Invalid target allowlist", "Service-principal object IDs cannot be empty.")
			return
		}
		c.allowed[target] = true
	}
	if !config.AllowedGroups.IsNull() {
		var groups []string
		resp.Diagnostics.Append(config.AllowedGroups.ElementsAs(ctx, &groups, false)...)
		if resp.Diagnostics.HasError() {
			return
		}
		for _, group := range groups {
			if group == "" {
				resp.Diagnostics.AddError("Invalid group allowlist", "Group object IDs cannot be empty.")
				return
			}
			c.allowedGroups[group] = true
		}
	}
	resp.ResourceData = c
}

func (p *localProvider) Resources(_ context.Context) []func() resource.Resource {
	return []func() resource.Resource{NewAssignment, NewUser, NewGroupMembership}
}

func (p *localProvider) DataSources(_ context.Context) []func() datasource.DataSource {
	return nil
}
