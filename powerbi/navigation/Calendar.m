let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false, HierarchicalNavigation=false]),
    Dates = List.Buffer(List.RemoveNulls(Table.SelectColumns(Database{[Schema="public", Item="rn_sample"]}[Data], {"review_date"})[review_date])),
    First = Date.StartOfYear(Date.From(List.Min(Dates))),
    Last = Date.EndOfYear(Date.From(List.Max(Dates))),
    Days = Table.FromColumns({List.Dates(First,Duration.Days(Last-First)+1,#duration(1,0,0,0))},{"day"}),
    Months = Table.AddColumn(Days,"period",each Date.ToText([day],"yyyy-MM","en-US"),type text),
    Rows = Table.AddColumn(Months,"yr",each Date.Year([day]),Int64.Type),
    Selected = Table.SelectColumns(Rows,{"day", "period", "yr"}),
    Typed = Table.TransformColumnTypes(Selected,{{"day", type date}, {"period", type text}, {"yr", Int64.Type}})
in
    Typed
