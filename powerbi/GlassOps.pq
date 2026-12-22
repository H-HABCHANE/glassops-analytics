// Power Query M. Name this function GlassOps and supply the full data/clean directory, including its trailing separator.
(folder as text) as record =>
let
    Read = (filename as text) as table =>
        Table.PromoteHeaders(
            Csv.Document(File.Contents(folder & filename), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
            [PromoteAllScalars=true]),
    SourceDeals = Table.TransformColumnTypes(Read("deals.csv"),
        {{"amount_eur", Int64.Type}, {"date", type date}}, "en-GB"),
    SourceFeedback = Table.TransformColumnTypes(Read("feedback.csv"),
        {{"score", Int64.Type}, {"nps_vote", Int64.Type}}),
    UniqueDeals = Table.RowCount(SourceDeals) = Table.RowCount(Table.Distinct(SourceDeals, {"opportunity_id"})),
    BadSurveys = Table.NestedJoin(SourceFeedback, {"opportunity_id"}, SourceDeals, {"opportunity_id"}, "missing", JoinKind.LeftAnti),
    Deals = if UniqueDeals then SourceDeals else error "Duplicate opportunity ID",
    Feedback = if Table.IsEmpty(BadSurveys) then
        Table.SelectColumns(SourceFeedback, {"response_id", "opportunity_id", "score", "nps_vote", "theme", "comment"})
        else error "Unmatched opportunity ID in survey file",
    Exceptions = Read("exceptions.csv")
in
    [Deals=Deals, Feedback=Feedback, Exceptions=Exceptions]
